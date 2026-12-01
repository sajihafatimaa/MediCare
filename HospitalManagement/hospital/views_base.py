"""
Saare hospital API views ka common base:
  - Token authentication
  - Sirf Admin permission
  - Consistent JSON (renderer + error handler)
  - Pagination, search, ordering, simple filters
  - Activity log (recent activities ke liye)
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.views import APIView

from .exceptions import api_exception_handler
from .models import log_activity
from .pagination import StandardPagination
from .permissions import IsAdminRole
from .renderers import EnvelopeJSONRenderer


class HospitalAPIMixin:
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdminRole]
    renderer_classes = [EnvelopeJSONRenderer]

    def get_exception_handler(self):
        return api_exception_handler


class HospitalAPIView(HospitalAPIMixin, APIView):
    pass


def apply_param_filters(request, queryset, filter_params):
    """
    filter_params = {'gender': 'gender', 'department': 'department_id'}
    URL mein ?gender=Male&department=2 aaye to queryset filter ho jata hai.
    """
    for param, lookup in filter_params.items():
        value = request.query_params.get(param)
        if value in (None, ''):
            continue
        if value.lower() in ('true', 'false'):
            value = value.capitalize()
        try:
            queryset = queryset.filter(**{lookup: value})
        except (ValueError, TypeError, DjangoValidationError):
            raise ValidationError({param: f'Invalid value for "{param}".'})
    return queryset


class HospitalModelViewSet(HospitalAPIMixin, viewsets.ModelViewSet):
    pagination_class = StandardPagination
    filter_backends = [SearchFilter, OrderingFilter]
    filter_params = {}
    entity_name = ''          # activity log mein dikhne wala naam, e.g. "Patient"

    def get_queryset(self):
        return apply_param_filters(self.request, super().get_queryset(), self.filter_params)

    # ---- activity log helpers
    def log(self, action, obj, extra=''):
        log_activity(self.request.user, action, self.entity_name, obj.pk,
                     f'{self.entity_name} "{obj}" {action.lower()}{extra}')

    def perform_create(self, serializer):
        obj = serializer.save()
        self.log('Created', obj)

    def perform_update(self, serializer):
        obj = serializer.save()
        self.log('Updated', obj)

    def perform_destroy(self, instance):
        label, pk = str(instance), instance.pk
        instance.delete()
        log_activity(self.request.user, 'Deleted', self.entity_name, pk,
                     f'{self.entity_name} "{label}" deleted')
