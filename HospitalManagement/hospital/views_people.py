"""Phase 2: Patients, Doctors, Nurses, Staff, Cashiers."""
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token

from .models import Doctor, Nurse, Patient, Staff, log_activity
from .serializers import (CashierSerializer, DoctorSerializer, NurseSerializer,
                          PatientSerializer, StaffSerializer)
from .views_base import HospitalModelViewSet


class PatientViewSet(HospitalModelViewSet):
    queryset = Patient.objects.all()
    serializer_class = PatientSerializer
    entity_name = 'Patient'
    search_fields = ['code', 'first_name', 'last_name', 'phone', 'email']
    ordering_fields = ['id', 'first_name', 'created_at']
    filter_params = {'gender': 'gender', 'blood_group': 'blood_group'}


class DoctorViewSet(HospitalModelViewSet):
    queryset = Doctor.objects.select_related('user', 'department')
    serializer_class = DoctorSerializer
    entity_name = 'Doctor'
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'specialization',
                     'phone', 'user__email']
    ordering_fields = ['id', 'user__first_name', 'experience_years', 'created_at']
    filter_params = {'department': 'department_id', 'specialization': 'specialization__icontains',
                     'gender': 'gender', 'is_active': 'user__is_active'}

    @transaction.atomic
    def perform_destroy(self, instance):
        label, pk, user = str(instance), instance.pk, instance.user
        user.delete()       # user delete hone par doctor profile bhi delete hota hai
        log_activity(self.request.user, 'Deleted', 'Doctor', pk, f'Doctor "{label}" deleted')

    def _set_active(self, request, doctor, value):
        doctor.user.is_active = value
        doctor.user.save(update_fields=['is_active'])
        if not value:
            Token.objects.filter(user=doctor.user).delete()
        self.log('Activated' if value else 'Deactivated', doctor)
        return Response(self.get_serializer(doctor).data)

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        return self._set_active(request, self.get_object(), False)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        return self._set_active(request, self.get_object(), True)


class NurseViewSet(HospitalModelViewSet):
    queryset = Nurse.objects.select_related('department')
    serializer_class = NurseSerializer
    entity_name = 'Nurse'
    search_fields = ['first_name', 'last_name', 'phone', 'email']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'department': 'department_id', 'shift': 'shift', 'gender': 'gender',
                     'is_active': 'is_active'}


class StaffViewSet(HospitalModelViewSet):
    queryset = Staff.objects.select_related('department')
    serializer_class = StaffSerializer
    entity_name = 'Staff'
    search_fields = ['first_name', 'last_name', 'phone', 'email', 'role']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'role': 'role', 'department': 'department_id', 'gender': 'gender',
                     'is_active': 'is_active'}


class CashierViewSet(HospitalModelViewSet):
    """Cashiers = Staff records jin ka role 'Cashier' hai."""
    queryset = Staff.objects.filter(role='Cashier').select_related('department')
    serializer_class = CashierSerializer
    entity_name = 'Cashier'
    search_fields = ['first_name', 'last_name', 'phone', 'email']
    ordering_fields = ['id', 'first_name', 'joining_date']
    filter_params = {'department': 'department_id', 'gender': 'gender', 'is_active': 'is_active'}

    def perform_create(self, serializer):
        obj = serializer.save(role='Cashier')
        self.log('Created', obj)
