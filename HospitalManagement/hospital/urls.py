from django.urls import path
from rest_framework.routers import SimpleRouter

from .views_billing import BillViewSet, PaymentViewSet
from .views_clinical import (AdmissionViewSet, AppointmentViewSet, MedicineViewSet,
                             PrescriptionViewSet)
from .views_facilities import DepartmentViewSet, RoomViewSet
from .views_people import (CashierViewSet, DoctorViewSet, NurseViewSet, PatientViewSet,
                           StaffViewSet)
from .views_reports import (AppointmentReportView, DashboardView, DepartmentStatsView,
                            PaymentReportView, RecentActivitiesView, RevenueReportView,
                            RoomOccupancyReportView)

router = SimpleRouter()
router.register('patients', PatientViewSet, basename='patient')
router.register('doctors', DoctorViewSet, basename='doctor')
router.register('nurses', NurseViewSet, basename='nurse')
router.register('staff', StaffViewSet, basename='staff')
router.register('cashiers', CashierViewSet, basename='cashier')
router.register('departments', DepartmentViewSet, basename='department')
router.register('rooms', RoomViewSet, basename='room')
router.register('appointments', AppointmentViewSet, basename='appointment')
router.register('admissions', AdmissionViewSet, basename='admission')
router.register('prescriptions', PrescriptionViewSet, basename='prescription')
router.register('medicines', MedicineViewSet, basename='medicine')
router.register('bills', BillViewSet, basename='bill')
router.register('payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='admin-dashboard'),
    path('reports/appointments/', AppointmentReportView.as_view()),
    path('reports/revenue/', RevenueReportView.as_view()),
    path('reports/payments/', PaymentReportView.as_view()),
    path('reports/rooms/', RoomOccupancyReportView.as_view()),
    path('reports/departments/', DepartmentStatsView.as_view()),
    path('reports/recent-activities/', RecentActivitiesView.as_view()),
] + router.urls
