"""Phase 9 & 10: Bills aur Payments."""
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError

from .models import Bill, Payment
from .serializers import BillSerializer, PaymentSerializer
from .views_base import HospitalModelViewSet


class BillViewSet(HospitalModelViewSet):
    queryset = Bill.objects.select_related('patient').prefetch_related('items', 'payments')
    serializer_class = BillSerializer
    entity_name = 'Bill'
    search_fields = ['bill_number', 'patient__first_name', 'patient__last_name', 'patient__code',
                     'description']
    ordering_fields = ['id', 'total_amount', 'paid_amount', 'due_date', 'created_at']
    filter_params = {'status': 'status', 'patient': 'patient_id', 'appointment': 'appointment_id',
                     'admission': 'admission_id', 'date_from': 'created_at__date__gte',
                     'date_to': 'created_at__date__lte'}

    def perform_destroy(self, instance):
        if instance.payments.exists():
            raise ValidationError('This bill has payments recorded and cannot be deleted.')
        super().perform_destroy(instance)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Unpaid + Partial bills (jin ka paisa abhi baqi hai)."""
        queryset = self.filter_queryset(self.get_queryset().filter(status__in=['Unpaid', 'Partial']))
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class PaymentViewSet(HospitalModelViewSet):
    queryset = Payment.objects.select_related('bill__patient', 'received_by')
    serializer_class = PaymentSerializer
    entity_name = 'Payment'
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']   # DELETE nahi (hisab kitab)
    search_fields = ['reference', 'bill__bill_number', 'bill__patient__first_name',
                     'bill__patient__last_name', 'notes']
    ordering_fields = ['id', 'amount', 'payment_date']
    filter_params = {'bill': 'bill_id', 'method': 'method', 'patient': 'bill__patient_id',
                     'date': 'payment_date', 'date_from': 'payment_date__gte',
                     'date_to': 'payment_date__lte'}

    def perform_create(self, serializer):
        obj = serializer.save(received_by=self.request.user)
        self.log('Created', obj)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Pending payments = wo bills jin ka balance baqi hai."""
        qs = Bill.objects.filter(status__in=['Unpaid', 'Partial']).select_related('patient')
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(BillSerializer(page, many=True).data)
