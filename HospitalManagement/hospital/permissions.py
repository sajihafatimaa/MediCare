from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Sirf Admin (superuser) ko access. Doctor ko 403 milega."""
    message = 'Only Admin can access this resource.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_superuser)


class IsDoctorRole(BasePermission):
    """Sirf active Doctor (group 'Doctor' + doctor profile) ko access."""
    message = 'Only a doctor account can access this resource.'

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        return user.groups.filter(name='Doctor').exists() and hasattr(user, 'doctor_profile')
