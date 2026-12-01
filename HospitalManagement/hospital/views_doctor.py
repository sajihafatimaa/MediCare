"""Doctor panel: read-only, sirf logged-in doctor ka apna data (/api/doctor/...)."""
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import Admission, Appointment, Patient, Prescription
from .pagination import StandardPagination
from .permissions import IsDoctorRole
from .renderers import EnvelopeJSONRenderer
from .serializers import (AdmissionSerializer, AppointmentSerializer, DoctorSerializer,
                          PatientSerializer, PrescriptionSerializer)


class DoctorAPIMixin:
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsDoctorRole]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler

    @property
    def doctor(self):
        return self.request.user.doctor_profile


class DoctorDashboardView(DoctorAPIMixin, APIView):
    def get(self, request):
        doctor = self.doctor
        today = timezone.localdate()
        appts = Appointment.objects.filter(doctor=doctor)
        patient_ids = set(appts.values_list('patient_id', flat=True)) \
            | set(Admission.objects.filter(doctor=doctor).values_list('patient_id', flat=True)) \
            | set(Prescription.objects.filter(doctor=doctor).values_list('patient_id', flat=True))
        data = {
            'doctor': DoctorSerializer(doctor).data,
            'summary': {
                'total_appointments': appts.count(),
                'upcoming_appointments': appts.filter(
                    appointment_date__gte=today, status__in=['Pending', 'Approved']).count(),
                'todays_appointments': appts.filter(appointment_date=today).count(),
                'pending_appointments': appts.filter(status='Pending').count(),
                'total_patients': len(patient_ids),
                'active_admissions': Admission.objects.filter(doctor=doctor, status='Admitted').count(),
                'total_prescriptions': Prescription.objects.filter(doctor=doctor).count(),
            },
        }
        return Response(data)


class _DoctorReadOnly(DoctorAPIMixin, viewsets.ReadOnlyModelViewSet):
    pagination_class = StandardPagination


class DoctorAppointmentViewSet(_DoctorReadOnly):
    serializer_class = AppointmentSerializer

    def get_queryset(self):
        return Appointment.objects.filter(doctor=self.doctor).select_related(
            'patient', 'doctor__user', 'doctor__department')


class DoctorPatientViewSet(_DoctorReadOnly):
    serializer_class = PatientSerializer

    def get_queryset(self):
        d = self.doctor
        return Patient.objects.filter(
            Q(appointments__doctor=d) | Q(admissions__doctor=d) | Q(prescriptions__doctor=d)
        ).distinct().order_by('-id')


class DoctorAdmissionViewSet(_DoctorReadOnly):
    serializer_class = AdmissionSerializer

    def get_queryset(self):
        return Admission.objects.filter(doctor=self.doctor).select_related(
            'patient', 'room', 'doctor__user')


class DoctorPrescriptionViewSet(_DoctorReadOnly):
    serializer_class = PrescriptionSerializer

    def get_queryset(self):
        return Prescription.objects.filter(doctor=self.doctor).select_related(
            'patient', 'doctor__user')
