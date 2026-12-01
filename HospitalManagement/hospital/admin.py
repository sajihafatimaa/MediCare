from django.contrib import admin

from . import models

for m in (models.Department, models.Patient, models.Doctor, models.Nurse, models.Staff, models.Room,
          models.Appointment, models.Admission, models.Medicine, models.Prescription,
          models.PrescriptionItem, models.Bill, models.BillItem, models.Payment, models.ActivityLog):
    admin.site.register(m)
