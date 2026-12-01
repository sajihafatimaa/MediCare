
from django.urls import path

from .views import (LoginAPIView, StaffRegisterAPIView, LogoutAPIView,
                    RefreshTokenAPIView, MeAPIView)


urlpatterns = [

    path(
        'login/',
        LoginAPIView.as_view(),
        name='login'
    ),

    path(
        'staff/register/',
        StaffRegisterAPIView.as_view(),
        name='staff-register'
    ),

    # --- Phase 1 additions ---
    path('auth/login/', LoginAPIView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutAPIView.as_view(), name='auth-logout'),
    path('auth/refresh/', RefreshTokenAPIView.as_view(), name='auth-refresh'),
    path('auth/me/', MeAPIView.as_view(), name='auth-me'),

]
