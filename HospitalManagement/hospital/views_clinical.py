"""Phase 5-8: Appointments, Admissions, Prescriptions, Medicines."""
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (Admission, Appointment, Medicine, Prescription, log_activity,
                     sync_room_status)
from .serializers import (AdmissionSerializer, AppointmentRemarksSerializer,
                          AppointmentSerializer, AppointmentStatusSerializer,
                          AssignRoomSerializer, DischargeSerializer, MedicineSerializer,
                          PrescriptionSerializer, StockAdjustSerializer, check_room_available)
from .views_base import HospitalModelViewSet


# ============================================================== Appointments
class AppointmentViewSet(HospitalModelViewSet):
    queryset = Appointment.objects.select_related('patient', 'doctor__user', 'doctor__department')
    serializer_class = AppointmentSerializer
    entity_name = 'Appointment'
    search_fields = ['patient__first_name', 'patient__last_name', 'patient__code', 'patient__phone',
                     'doctor__user__first_name', 'doctor__user__last_name', 'reason']
    ordering_fields = ['id', 'appointment_date', 'appointment_time', 'created_at']
    # /appointments/?date=2026-12-01&doctor=3&status=Pending
    filter_params = {'status': 'status', 'doctor': 'doctor_id', 'patient': 'patient_id',
                     'date': 'appointment_date', 'date_from': 'appointment_date__gte',
                     'date_to': 'appointment_date__lte', 'department': 'doctor__department_id'}

    def _change_status(self, appointment, new_status, remarks=None):
        if new_status not in Appointment.TRANSITIONS[appointment.status]:
            raise ValidationError(
                {'status': f'Cannot change status from {appointment.status} to {new_status}.'})
        appointment.status = new_status
        if remarks:
            appointment.admin_remarks = remarks
        appointment.save(update_fields=['status', 'admin_remarks', 'updated_at'])
        self.log('Updated', appointment, f' (status: {new_status})')
        return Response(self.get_serializer(appointment).data)

    def _quick_action(self, request, new_status):
        serializer = AppointmentRemarksSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._change_status(self.get_object(), new_status, serializer.validated_data.get('remarks'))

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._quick_action(request, 'Approved')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._quick_action(request, 'Rejected')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        return self._quick_action(request, 'Cancelled')

    @action(detail=True, methods=['post', 'patch'], url_path='status')
    def set_status(self, request, pk=None):
        serializer = AppointmentStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._change_status(self.get_object(), serializer.validated_data['status'],
                                   serializer.validated_data.get('remarks'))


# =============================================================== Admissions
class AdmissionViewSet(HospitalModelViewSet):
    queryset = Admission.objects.select_related('patient', 'room', 'doctor__user')
    serializer_class = AdmissionSerializer
    entity_name = 'Admission'
    search_fields = ['patient__first_name', 'patient__last_name', 'patient__code', 'room__room_number',
                     'diagnosis', 'reason']
    ordering_fields = ['id', 'admission_date', 'discharge_date']
    filter_params = {'status': 'status', 'patient': 'patient_id', 'room': 'room_id',
                     'doctor': 'doctor_id', 'date_from': 'admission_date__date__gte',
                     'date_to': 'admission_date__date__lte'}

    @transaction.atomic
    def perform_destroy(self, instance):
        room, label, pk = instance.room, str(instance), instance.pk
        instance.delete()
        sync_room_status(room)
        log_activity(self.request.user, 'Deleted', 'Admission', pk, f'Admission "{label}" deleted')

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def discharge(self, request, pk=None):
        admission = self.get_object()
        if admission.status == 'Discharged':
            raise ValidationError({'status': 'Patient is already discharged.'})
        serializer = DischargeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        when = serializer.validated_data.get('discharge_date') or timezone.now()
        if when < admission.admission_date:
            raise ValidationError({'discharge_date': 'Discharge date cannot be before admission date.'})
        admission.discharge_date = when
        admission.status = 'Discharged'
        if serializer.validated_data.get('notes'):
            admission.notes = serializer.validated_data['notes']
        admission.save()
        sync_room_status(admission.room)
        self.log('Discharged', admission)
        return Response(self.get_serializer(admission).data)

    @action(detail=True, methods=['post'], url_path='assign-room')
    @transaction.atomic
    def assign_room(self, request, pk=None):
        admission = self.get_object()
        if admission.status != 'Admitted':
            raise ValidationError({'status': 'Only currently admitted patients can be moved.'})
        serializer = AssignRoomSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_room = serializer.validated_data['room']
        if new_room == admission.room:
            raise ValidationError({'room': 'Patient is already in this room.'})
        check_room_available(new_room)
        old_room = admission.room
        admission.room = new_room
        admission.save(update_fields=['room', 'updated_at'])
        sync_room_status(old_room)
        sync_room_status(new_room)
        self.log('Updated', admission, f' (moved to {new_room})')
        return Response(self.get_serializer(admission).data)


# ============================================================ Prescriptions
class PrescriptionViewSet(HospitalModelViewSet):
    queryset = Prescription.objects.select_related('patient', 'doctor__user').prefetch_related(
        'items__medicine')
    serializer_class = PrescriptionSerializer
    entity_name = 'Prescription'
    search_fields = ['patient__first_name', 'patient__last_name', 'patient__code',
                     'doctor__user__first_name', 'doctor__user__last_name', 'diagnosis',
                     'items__medicine__name']
    ordering_fields = ['id', 'created_at']
    filter_params = {'patient': 'patient_id', 'doctor': 'doctor_id', 'appointment': 'appointment_id',
                     'date_from': 'created_at__date__gte', 'date_to': 'created_at__date__lte'}

    def get_queryset(self):
        return super().get_queryset().distinct()


# ================================================================ Medicines
class MedicineViewSet(HospitalModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
    entity_name = 'Medicine'
    search_fields = ['name', 'generic_name', 'category', 'manufacturer']
    ordering_fields = ['id', 'name', 'price', 'quantity', 'expiry_date']
    filter_params = {'category': 'category__icontains', 'is_active': 'is_active'}

    @action(detail=False, methods=['get'], url_path='low-stock')
    def low_stock(self, request):
        """Wo medicines jin ka stock threshold se kam ya barabar hai."""
        queryset = self.filter_queryset(
            self.get_queryset().filter(quantity__lte=F('low_stock_threshold')))
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def stock(self, request, pk=None):
        """Stock badhana (add), ghatana (remove) ya seedha set karna."""
        medicine = self.get_object()
        serializer = StockAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        act, qty = serializer.validated_data['action'], serializer.validated_data['quantity']
        if act == 'add':
            medicine.quantity += qty
        elif act == 'remove':
            if qty > medicine.quantity:
                raise ValidationError({'quantity': f'Only {medicine.quantity} in stock.'})
            medicine.quantity -= qty
        else:
            medicine.quantity = qty
        medicine.save(update_fields=['quantity', 'updated_at'])
        self.log('Updated', medicine, f' (stock {act} {qty} -> {medicine.quantity})')
        return Response(self.get_serializer(medicine).data)
