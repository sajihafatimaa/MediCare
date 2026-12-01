"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from hospital import views_doctor, views_public
from rest_framework.routers import SimpleRouter
from django.conf import settings
from django.urls import re_path
from django.views.static import serve

def frontend(request, path=''):
    """Website (HTML/CSS/JS) bhi Django hi serve karta hai: http://127.0.0.1:8000/"""
    response = serve(request, path or 'index.html', document_root=settings.BASE_DIR / 'frontend')
    response['Cache-Control'] = 'no-store'
    return response


def health(request):
    """GET /api/health/ -> frontend/start script yahi check karte hain ke server zinda hai."""
    return JsonResponse({'status': 'ok'})


doctor_router = SimpleRouter()
doctor_router.register('appointments', views_doctor.DoctorAppointmentViewSet, basename='doctor-appointment')
doctor_router.register('patients', views_doctor.DoctorPatientViewSet, basename='doctor-patient')
doctor_router.register('admissions', views_doctor.DoctorAdmissionViewSet, basename='doctor-admission')
doctor_router.register('prescriptions', views_doctor.DoctorPrescriptionViewSet, basename='doctor-prescription')

urlpatterns = [
    path('api/health/', health, name='health'),
    path('api/public/doctors/', views_public.PublicDoctorsView.as_view()),
    path('api/public/departments/', views_public.PublicDepartmentsView.as_view()),
    path('api/public/appointments/', views_public.PublicAppointmentView.as_view()),
    path('api/doctor/dashboard/', views_doctor.DoctorDashboardView.as_view()),
    path('api/doctor/', include(doctor_router.urls)),
    path('admin/', admin.site.urls),
    path('api/admin/', include('hospital.urls')),
    path('api/', include('accounts.urls')),
    re_path(r'^(?P<path>.*)$', frontend),   # sab se aakhir mein (API/admin ke baad)
]
