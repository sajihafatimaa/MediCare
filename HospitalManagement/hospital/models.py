"""
MediCare Hospital Management System - Database models.

Login roles sirf 2 hain: Admin (superuser) aur Doctor (group "Doctor").
Nurse / Staff / Cashier sirf hospital records hain (un ka login nahi hota).
"""
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')]


# ---------------------------------------------------------------- Department
class Department(TimeStamped):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


# ------------------------------------------------------------------- Patient
class Patient(TimeStamped):
    BLOOD_GROUPS = [(b, b) for b in ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']]

    code = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    date_of_birth = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS, blank=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    allergies = models.TextField(blank=True)
    medical_history = models.TextField(blank=True)

    class Meta:
        ordering = ['-id']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.code:
            self.code = f'PAT-{self.pk:05d}'
            super().save(update_fields=['code'])

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = timezone.localdate()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    def __str__(self):
        return f'{self.code} - {self.full_name}'


# -------------------------------------------------------------------- Doctor
class Doctor(TimeStamped):
    # Doctor ka login account Django ke User table mein hota hai (OneToOne)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name='doctors', null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    specialization = models.CharField(max_length=100)
    qualification = models.CharField(max_length=200, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    available_days = models.CharField(max_length=100, blank=True, help_text='e.g. Mon,Tue,Wed')

    class Meta:
        ordering = ['-id']

    @property
    def full_name(self):
        return f'{self.user.first_name} {self.user.last_name}'.strip() or self.user.username

    def __str__(self):
        return f'Dr. {self.full_name}'


# --------------------------------------------------------- Nurse / Staff (records)
class Nurse(TimeStamped):
    SHIFTS = [('Morning', 'Morning'), ('Evening', 'Evening'), ('Night', 'Night')]

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name='nurses', null=True, blank=True)
    shift = models.CharField(max_length=10, choices=SHIFTS, default='Morning')
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    joining_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-id']

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def __str__(self):
        return self.full_name


class Staff(TimeStamped):
    """Cashier, Receptionist, Pharmacist wagaira. role='Cashier' => cashier record."""
    ROLES = [('Cashier', 'Cashier'), ('Receptionist', 'Receptionist'),
             ('Pharmacist', 'Pharmacist'), ('Lab Technician', 'Lab Technician'),
             ('Cleaner', 'Cleaner'), ('Security', 'Security'), ('Other', 'Other')]

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    role = models.CharField(max_length=20, choices=ROLES, default='Other')
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name='staff_members', null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    joining_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-id']
        verbose_name_plural = 'staff'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def __str__(self):
        return f'{self.full_name} ({self.role})'


# ---------------------------------------------------------------------- Room
class Room(TimeStamped):
    TYPES = [('General', 'General'), ('Private', 'Private'), ('Semi-Private', 'Semi-Private'),
             ('ICU', 'ICU'), ('Emergency', 'Emergency'), ('Operation Theatre', 'Operation Theatre')]
    STATUSES = [('Available', 'Available'), ('Occupied', 'Occupied'), ('Maintenance', 'Maintenance')]

    room_number = models.CharField(max_length=20, unique=True)
    room_type = models.CharField(max_length=20, choices=TYPES, default='General')
    floor = models.IntegerField(default=0)
    capacity = models.PositiveIntegerField(default=1, help_text='Beds in this room')
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=15, choices=STATUSES, default='Available')
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name='rooms', null=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['room_number']

    @property
    def current_occupancy(self):
        return self.admissions.filter(status='Admitted').count()

    def __str__(self):
        return f'Room {self.room_number}'


def sync_room_status(room):
    """Room ka status admissions ke hisaab se theek karta hai (Maintenance ko nahi chhedta)."""
    if room.status == 'Maintenance':
        return room
    room.status = 'Occupied' if room.current_occupancy >= room.capacity else 'Available'
    room.save(update_fields=['status', 'updated_at'])
    return room


# --------------------------------------------------------------- Appointment
class Appointment(TimeStamped):
    STATUSES = [('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected'),
                ('Cancelled', 'Cancelled'), ('Completed', 'Completed')]

    # Kaunsa status kis status se ban sakta hai
    TRANSITIONS = {
        'Pending': ['Approved', 'Rejected', 'Cancelled'],
        'Approved': ['Completed', 'Cancelled'],
        'Rejected': [], 'Cancelled': [], 'Completed': [],
    }

    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name='appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name='appointments')
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default='Pending')
    admin_remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-appointment_date', '-appointment_time']

    def __str__(self):
        return f'{self.patient} with {self.doctor} on {self.appointment_date}'


# --------------------------------------------------------------- Admission
class Admission(TimeStamped):
    STATUSES = [('Admitted', 'Admitted'), ('Discharged', 'Discharged')]

    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name='admissions')
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='admissions')
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name='admissions',
                               null=True, blank=True)
    admission_date = models.DateTimeField(default=timezone.now)
    discharge_date = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default='Admitted')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-admission_date']

    def __str__(self):
        return f'{self.patient} in {self.room}'


# ------------------------------------------------------------------ Medicine
class Medicine(TimeStamped):
    name = models.CharField(max_length=150)
    generic_name = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=100, blank=True)
    manufacturer = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    quantity = models.PositiveIntegerField(default=0, help_text='Stock in hand')
    low_stock_threshold = models.PositiveIntegerField(default=10)
    expiry_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold

    def __str__(self):
        return self.name


# ------------------------------------------------------------- Prescription
class Prescription(TimeStamped):
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name='prescriptions')
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name='prescriptions')
    appointment = models.ForeignKey(Appointment, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='prescriptions')
    diagnosis = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'Prescription #{self.pk} for {self.patient}'


class PrescriptionItem(models.Model):
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name='prescription_items')
    dosage = models.CharField(max_length=100, help_text='e.g. 500mg')
    frequency = models.CharField(max_length=100, help_text='e.g. 3 times a day')
    duration_days = models.PositiveIntegerField(default=1)
    quantity = models.PositiveIntegerField(default=1)
    instructions = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f'{self.medicine} - {self.dosage}'


# --------------------------------------------------------------- Bill / Payment
class Bill(TimeStamped):
    STATUSES = [('Unpaid', 'Unpaid'), ('Partial', 'Partial'), ('Paid', 'Paid')]

    bill_number = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, related_name='bills')
    appointment = models.ForeignKey(Appointment, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='bills')
    admission = models.ForeignKey(Admission, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='bills')
    description = models.CharField(max_length=255, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=10, choices=STATUSES, default='Unpaid')
    due_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-id']

    @property
    def balance(self):
        return self.total_amount - self.paid_amount

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.bill_number:
            self.bill_number = f'BILL-{self.pk:05d}'
            super().save(update_fields=['bill_number'])

    def _set_status(self):
        if self.total_amount > 0 and self.paid_amount >= self.total_amount:
            self.status = 'Paid'
        elif self.paid_amount > 0:
            self.status = 'Partial'
        else:
            self.status = 'Unpaid'

    def recalculate_totals(self):
        """Items ke hisaab se subtotal, total aur status dobara calculate karta hai."""
        self.subtotal = sum((i.line_total for i in self.items.all()), Decimal('0.00'))
        self.total_amount = max(self.subtotal - self.discount + self.tax, Decimal('0.00'))
        self._set_status()
        self.save(update_fields=['subtotal', 'total_amount', 'status', 'updated_at'])

    def refresh_payments(self):
        """Payments ke hisaab se paid_amount aur status dobara calculate karta hai."""
        self.paid_amount = self.payments.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        self._set_status()
        self.save(update_fields=['paid_amount', 'status', 'updated_at'])

    def __str__(self):
        return self.bill_number


class BillItem(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return self.description


class Payment(TimeStamped):
    METHODS = [('Cash', 'Cash'), ('Card', 'Card'), ('Bank Transfer', 'Bank Transfer'),
               ('Mobile Wallet', 'Mobile Wallet'), ('Insurance', 'Insurance')]

    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=15, choices=METHODS, default='Cash')
    payment_date = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=100, blank=True, help_text='Transaction / receipt no.')
    notes = models.CharField(max_length=255, blank=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='payments_received')

    class Meta:
        ordering = ['-payment_date', '-id']

    def __str__(self):
        return f'{self.bill} - {self.amount}'


# -------------------------------------------------------------- Activity log
class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=30)
    entity = models.CharField(max_length=50)
    entity_id = models.PositiveIntegerField(null=True, blank=True)
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.description


def log_activity(user, action, entity, entity_id, description):
    ActivityLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action, entity=entity, entity_id=entity_id, description=description[:255],
    )
