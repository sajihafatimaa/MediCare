"""Public website endpoints (login ke baghair): /api/public/..."""
import datetime

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import Appointment, Department, Doctor, Patient
from .renderers import EnvelopeJSONRenderer


class PublicAPIMixin:
    authentication_classes = []          # token ki zaroorat nahi (purana/ghalat token bhi ignore)
    permission_classes = [AllowAny]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler


class PublicDepartmentsView(PublicAPIMixin, APIView):
    def get(self, request):
        rows = Department.objects.filter(is_active=True).order_by('name')
        return Response([{'id': d.id, 'name': d.name, 'description': d.description} for d in rows])


class PublicDoctorsView(PublicAPIMixin, APIView):
    def get(self, request):
        rows = Doctor.objects.filter(user__is_active=True).select_related('user', 'department')
        return Response([{
            'id': d.id, 'username': d.user.username, 'full_name': d.full_name,
            'specialization': d.specialization, 'qualification': d.qualification,
            'experience_years': d.experience_years, 'consultation_fee': str(d.consultation_fee),
            'available_days': d.available_days, 'department': d.department_id,
            'department_name': d.department.name if d.department else '',
        } for d in rows])


class PublicAppointmentSerializer(serializers.Serializer):
    patient_name = serializers.CharField(max_length=200)
    gender = serializers.ChoiceField(choices=['Male', 'Female', 'Other'])
    phone = serializers.CharField(max_length=20)
    doctor = serializers.IntegerField()
    department = serializers.CharField(required=False, allow_blank=True)
    appointment_date = serializers.DateField()
    appointment_time = serializers.TimeField()

    def validate(self, attrs):
        try:
            doctor = Doctor.objects.select_related('user').get(pk=attrs['doctor'])
        except Doctor.DoesNotExist:
            raise serializers.ValidationError({'doctor': 'Doctor not found.'})
        if not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is not available.'})
        if attrs['appointment_date'] < timezone.localdate():
            raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
        if Appointment.objects.filter(doctor=doctor, appointment_date=attrs['appointment_date'],
                                      appointment_time=attrs['appointment_time'],
                                      status__in=['Pending', 'Approved']).exists():
            raise serializers.ValidationError('That time slot is already booked. Please choose another.')
        attrs['doctor_obj'] = doctor
        return attrs


class PublicAppointmentView(PublicAPIMixin, APIView):
    @transaction.atomic
    def post(self, request):
        s = PublicAppointmentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        first, _, last = d['patient_name'].strip().partition(' ')
        patient = Patient.objects.create(first_name=first, last_name=last.strip(),
                                         gender=d['gender'], phone=d['phone'])
        appt = Appointment.objects.create(
            patient=patient, doctor=d['doctor_obj'], appointment_date=d['appointment_date'],
            appointment_time=d['appointment_time'], status='Pending',
            reason='Booked from the public website')
        return Response({'id': appt.id, 'status': appt.status, 'patient': patient.code},
                        status=201)
