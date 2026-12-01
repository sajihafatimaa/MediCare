"""
Serializers = data ko JSON <-> database object mein badalte hain aur validation karte hain.
"""
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authtoken.models import Token

from .models import (
    Admission, Appointment, Bill, BillItem, Department, Doctor, Medicine, Nurse,
    Patient, Payment, Prescription, PrescriptionItem, Room, Staff, sync_room_status,
)


# =============================================================== Department
class DepartmentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    doctors_count = serializers.SerializerMethodField()
    nurses_count = serializers.SerializerMethodField()
    rooms_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ['id', 'name', 'description', 'location', 'phone', 'is_active',
                  'doctors_count', 'nurses_count', 'rooms_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_doctors_count(self, obj):
        return obj.doctors.count()

    def get_nurses_count(self, obj):
        return obj.nurses.count()

    def get_rooms_count(self, obj):
        return obj.rooms.count()


# ================================================================= Patient
class PatientSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()

    class Meta:
        model = Patient
        fields = ['id', 'code', 'first_name', 'last_name', 'full_name', 'gender', 'date_of_birth',
                  'age', 'phone', 'email', 'address', 'blood_group', 'emergency_contact_name',
                  'emergency_contact_phone', 'allergies', 'medical_history',
                  'created_at', 'updated_at']
        read_only_fields = ['code', 'created_at', 'updated_at']

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        return value


# ================================================================== Doctor
class DoctorSerializer(serializers.ModelSerializer):
    # Ye fields Django User table se aate hain (login account)
    username = serializers.CharField(source='user.username', max_length=150)
    email = serializers.EmailField(source='user.email')
    first_name = serializers.CharField(source='user.first_name', max_length=150)
    last_name = serializers.CharField(source='user.last_name', max_length=150,
                                      required=False, allow_blank=True)
    is_active = serializers.BooleanField(source='user.is_active', default=True)
    password = serializers.CharField(write_only=True, required=False, style={'input_type': 'password'})
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Doctor
        fields = ['id', 'username', 'password', 'email', 'first_name', 'last_name', 'full_name',
                  'is_active', 'gender', 'phone', 'department', 'department_name',
                  'specialization', 'qualification', 'experience_years', 'consultation_fee',
                  'available_days', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'consultation_fee': {'min_value': 0}}

    def validate_username(self, value):
        if self.instance is not None:
            if value != self.instance.user.username:
                raise serializers.ValidationError('Username cannot be changed.')
            return value
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('Username already exists.')
        return value

    def validate_email(self, value):
        qs = User.objects.filter(email__iexact=value)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise serializers.ValidationError('Email already registered.')
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'Password is required to create a doctor account.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop('user')
        password = validated_data.pop('password')
        user = User.objects.create_user(
            username=user_data['username'], email=user_data['email'], password=password,
            first_name=user_data['first_name'], last_name=user_data.get('last_name', ''),
            is_active=user_data.get('is_active', True),
        )
        group, _ = Group.objects.get_or_create(name='Doctor')
        user.groups.add(group)
        return Doctor.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        password = validated_data.pop('password', None)
        user = instance.user
        for field in ('email', 'first_name', 'last_name', 'is_active'):
            if field in user_data:
                setattr(user, field, user_data[field])
        if password:
            user.set_password(password)
        user.save()
        if password or not user.is_active:
            Token.objects.filter(user=user).delete()   # purana token chalna band
        return super().update(instance, validated_data)


# ============================================================ Nurse / Staff
class NurseSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Nurse
        fields = ['id', 'first_name', 'last_name', 'full_name', 'gender', 'phone', 'email', 'address',
                  'department', 'department_name', 'shift', 'salary', 'joining_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'salary': {'min_value': 0}}


class StaffSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)

    class Meta:
        model = Staff
        fields = ['id', 'first_name', 'last_name', 'full_name', 'gender', 'phone', 'email', 'address',
                  'role', 'department', 'department_name', 'salary', 'joining_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'salary': {'min_value': 0}}


class CashierSerializer(StaffSerializer):
    """Cashier = Staff jis ka role hamesha 'Cashier' hota hai."""

    class Meta(StaffSerializer.Meta):
        read_only_fields = StaffSerializer.Meta.read_only_fields + ['role']


# ==================================================================== Room
class RoomSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True, allow_null=True)
    current_occupancy = serializers.ReadOnlyField()
    available_beds = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'room_number', 'room_type', 'floor', 'capacity', 'price_per_day', 'status',
                  'department', 'department_name', 'description', 'current_occupancy',
                  'available_beds', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'capacity': {'min_value': 1}, 'price_per_day': {'min_value': 0}}

    def get_available_beds(self, obj):
        return max(obj.capacity - obj.current_occupancy, 0)

    def validate(self, attrs):
        room = self.instance
        if room is not None:
            capacity = attrs.get('capacity', room.capacity)
            if capacity < room.current_occupancy:
                raise serializers.ValidationError(
                    {'capacity': f'Capacity cannot be less than current occupancy ({room.current_occupancy}).'})
            if attrs.get('status') == 'Maintenance' and room.current_occupancy > 0:
                raise serializers.ValidationError(
                    {'status': 'Room has admitted patients. Discharge or move them before Maintenance.'})
        return attrs

    def create(self, validated_data):
        requested = validated_data.pop('status', 'Available')
        validated_data['status'] = 'Maintenance' if requested == 'Maintenance' else 'Available'
        return sync_room_status(super().create(validated_data))

    def update(self, instance, validated_data):
        requested = validated_data.pop('status', None)
        if requested == 'Maintenance':
            instance.status = 'Maintenance'
        elif requested in ('Available', 'Occupied'):
            instance.status = 'Available'      # Occupied khud admissions se set hota hai
        room = super().update(instance, validated_data)
        return sync_room_status(room)


class RoomStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['Available', 'Maintenance'])


# =========================================================== Appointment
class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)
    department_name = serializers.CharField(source='doctor.department.name', read_only=True,
                                            allow_null=True)

    class Meta:
        model = Appointment
        fields = ['id', 'patient', 'patient_name', 'doctor', 'doctor_name', 'department_name',
                  'appointment_date', 'appointment_time', 'reason', 'status', 'admin_remarks',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        inst = self.instance
        doctor = attrs.get('doctor', inst.doctor if inst else None)
        date = attrs.get('appointment_date', inst.appointment_date if inst else None)
        time = attrs.get('appointment_time', inst.appointment_time if inst else None)
        status = attrs.get('status', inst.status if inst else 'Pending')

        if inst is None:
            if status not in ('Pending', 'Approved'):
                raise serializers.ValidationError({'status': 'New appointment must be Pending or Approved.'})
            if date < timezone.localdate():
                raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
        else:
            if 'appointment_date' in attrs and date != inst.appointment_date and date < timezone.localdate():
                raise serializers.ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})
            if status != inst.status and status not in Appointment.TRANSITIONS[inst.status]:
                raise serializers.ValidationError(
                    {'status': f'Cannot change status from {inst.status} to {status}.'})

        if doctor is not None and not doctor.user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is deactivated.'})

        if status in ('Pending', 'Approved'):
            clash = Appointment.objects.filter(doctor=doctor, appointment_date=date,
                                               appointment_time=time,
                                               status__in=['Pending', 'Approved'])
            if inst is not None:
                clash = clash.exclude(pk=inst.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    'This doctor already has an appointment at that date and time.')
        return attrs


class AppointmentStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[s[0] for s in Appointment.STATUSES])
    remarks = serializers.CharField(required=False, allow_blank=True)


class AppointmentRemarksSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True)


# ============================================================ Admission
def check_room_available(room):
    if room.status == 'Maintenance':
        raise serializers.ValidationError({'room': f'{room} is under maintenance.'})
    if room.current_occupancy >= room.capacity:
        raise serializers.ValidationError({'room': f'{room} is full.'})


class AdmissionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    room_number = serializers.CharField(source='room.room_number', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True, allow_null=True)

    class Meta:
        model = Admission
        fields = ['id', 'patient', 'patient_name', 'room', 'room_number', 'doctor', 'doctor_name',
                  'admission_date', 'discharge_date', 'reason', 'diagnosis', 'status', 'notes',
                  'created_at', 'updated_at']
        read_only_fields = ['discharge_date', 'status', 'created_at', 'updated_at']

    def validate(self, attrs):
        inst = self.instance
        if inst is None:
            patient = attrs['patient']
            if Admission.objects.filter(patient=patient, status='Admitted').exists():
                raise serializers.ValidationError({'patient': 'This patient is already admitted.'})
            check_room_available(attrs['room'])
        else:
            if 'patient' in attrs and attrs['patient'] != inst.patient:
                raise serializers.ValidationError({'patient': 'Patient cannot be changed.'})
            if inst.status == 'Discharged' and 'room' in attrs and attrs['room'] != inst.room:
                raise serializers.ValidationError({'room': 'Discharged admission cannot change room.'})
            if 'room' in attrs and attrs['room'] != inst.room:
                check_room_available(attrs['room'])
        if attrs.get('doctor') is not None and not attrs['doctor'].user.is_active:
            raise serializers.ValidationError({'doctor': 'This doctor is deactivated.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        admission = super().create(validated_data)
        sync_room_status(admission.room)
        return admission

    @transaction.atomic
    def update(self, instance, validated_data):
        old_room = instance.room
        admission = super().update(instance, validated_data)
        if admission.room_id != old_room.pk:
            sync_room_status(old_room)
            sync_room_status(admission.room)
        return admission


class DischargeSerializer(serializers.Serializer):
    discharge_date = serializers.DateTimeField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class AssignRoomSerializer(serializers.Serializer):
    room = serializers.PrimaryKeyRelatedField(queryset=Room.objects.all())


# ============================================================== Medicine
class MedicineSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)
    is_low_stock = serializers.ReadOnlyField()

    class Meta:
        model = Medicine
        fields = ['id', 'name', 'generic_name', 'category', 'manufacturer', 'description', 'price',
                  'quantity', 'low_stock_threshold', 'is_low_stock', 'expiry_date', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        extra_kwargs = {'price': {'min_value': 0}}


class StockAdjustSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['add', 'remove', 'set'])
    quantity = serializers.IntegerField(min_value=0)

    def validate(self, attrs):
        if attrs['action'] in ('add', 'remove') and attrs['quantity'] < 1:
            raise serializers.ValidationError({'quantity': 'Quantity must be at least 1.'})
        return attrs


# ========================================================== Prescription
class PrescriptionItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source='medicine.name', read_only=True)

    class Meta:
        model = PrescriptionItem
        fields = ['id', 'medicine', 'medicine_name', 'dosage', 'frequency', 'duration_days',
                  'quantity', 'instructions']
        extra_kwargs = {'duration_days': {'min_value': 1}, 'quantity': {'min_value': 1}}

    def validate_medicine(self, value):
        if not value.is_active:
            raise serializers.ValidationError(f'{value.name} is not active.')
        return value


class PrescriptionSerializer(serializers.ModelSerializer):
    items = PrescriptionItemSerializer(many=True, allow_empty=False)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)

    class Meta:
        model = Prescription
        fields = ['id', 'patient', 'patient_name', 'doctor', 'doctor_name', 'appointment',
                  'diagnosis', 'notes', 'items', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        inst = self.instance
        patient = attrs.get('patient', inst.patient if inst else None)
        doctor = attrs.get('doctor', inst.doctor if inst else None)
        appointment = attrs.get('appointment', inst.appointment if inst else None)
        if appointment is not None and (appointment.patient_id != patient.pk
                                        or appointment.doctor_id != doctor.pk):
            raise serializers.ValidationError(
                {'appointment': 'Appointment must belong to the same patient and doctor.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop('items')
        prescription = Prescription.objects.create(**validated_data)
        PrescriptionItem.objects.bulk_create(
            [PrescriptionItem(prescription=prescription, **i) for i in items])
        return prescription

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop('items', None)
        instance = super().update(instance, validated_data)
        if items is not None:               # items bheje hain to purane replace ho jayenge
            instance.items.all().delete()
            PrescriptionItem.objects.bulk_create(
                [PrescriptionItem(prescription=instance, **i) for i in items])
        return instance


# ======================================================== Bill / Payment
class BillItemSerializer(serializers.ModelSerializer):
    line_total = serializers.ReadOnlyField()

    class Meta:
        model = BillItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'line_total']
        extra_kwargs = {'quantity': {'min_value': 1}, 'unit_price': {'min_value': 0}}


class BillPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'method', 'payment_date', 'reference']


class BillSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True, allow_empty=False)
    payments = BillPaymentSerializer(many=True, read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Bill
        fields = ['id', 'bill_number', 'patient', 'patient_name', 'appointment', 'admission',
                  'description', 'items', 'subtotal', 'discount', 'tax', 'total_amount',
                  'paid_amount', 'balance', 'status', 'due_date', 'payments',
                  'created_at', 'updated_at']
        read_only_fields = ['bill_number', 'subtotal', 'total_amount', 'paid_amount', 'status',
                            'created_at', 'updated_at']
        extra_kwargs = {'discount': {'min_value': 0}, 'tax': {'min_value': 0}}

    def validate(self, attrs):
        inst = self.instance
        patient = attrs.get('patient', inst.patient if inst else None)
        if inst is not None and 'patient' in attrs and attrs['patient'] != inst.patient:
            raise serializers.ValidationError({'patient': 'Patient cannot be changed on a bill.'})
        for key in ('appointment', 'admission'):
            obj = attrs.get(key)
            if obj is not None and obj.patient_id != patient.pk:
                raise serializers.ValidationError({key: f'This {key} belongs to another patient.'})

        items = attrs.get('items')
        if items is not None:
            subtotal = sum((i['quantity'] * i['unit_price'] for i in items), Decimal('0.00'))
        else:
            subtotal = inst.subtotal
        discount = attrs.get('discount', inst.discount if inst else Decimal('0.00'))
        tax = attrs.get('tax', inst.tax if inst else Decimal('0.00'))
        if discount > subtotal:
            raise serializers.ValidationError({'discount': f'Discount cannot exceed subtotal ({subtotal}).'})
        total = subtotal - discount + tax
        if inst is not None and total < inst.paid_amount:
            raise serializers.ValidationError(
                f'New total ({total}) cannot be less than the amount already paid ({inst.paid_amount}).')
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop('items')
        bill = Bill.objects.create(**validated_data)
        BillItem.objects.bulk_create([BillItem(bill=bill, **i) for i in items])
        bill.recalculate_totals()
        return bill

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop('items', None)
        instance = super().update(instance, validated_data)
        if items is not None:
            instance.items.all().delete()
            BillItem.objects.bulk_create([BillItem(bill=instance, **i) for i in items])
        instance.recalculate_totals()
        return instance


class PaymentSerializer(serializers.ModelSerializer):
    bill_number = serializers.CharField(source='bill.bill_number', read_only=True)
    patient_name = serializers.CharField(source='bill.patient.full_name', read_only=True)
    received_by_name = serializers.CharField(source='received_by.username', read_only=True,
                                             allow_null=True)

    class Meta:
        model = Payment
        fields = ['id', 'bill', 'bill_number', 'patient_name', 'amount', 'method', 'payment_date',
                  'reference', 'notes', 'received_by', 'received_by_name', 'created_at', 'updated_at']
        read_only_fields = ['received_by', 'created_at', 'updated_at']
        extra_kwargs = {'amount': {'min_value': Decimal('0.01')}}

    def validate(self, attrs):
        inst = self.instance
        if inst is not None:
            if 'bill' in attrs and attrs['bill'] != inst.bill:
                raise serializers.ValidationError({'bill': 'Bill cannot be changed on a payment.'})
            bill = inst.bill
            allowed = bill.balance + inst.amount     # apni purani amount wapas jama
        else:
            bill = attrs['bill']
            allowed = bill.balance
        if 'amount' in attrs or inst is None:
            if allowed <= 0:
                raise serializers.ValidationError({'bill': 'This bill is already fully paid.'})
            if attrs['amount'] > allowed:
                raise serializers.ValidationError(
                    {'amount': f'Amount exceeds the pending balance ({allowed}).'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        payment = super().create(validated_data)
        payment.bill.refresh_payments()
        return payment

    @transaction.atomic
    def update(self, instance, validated_data):
        payment = super().update(instance, validated_data)
        payment.bill.refresh_payments()
        return payment
