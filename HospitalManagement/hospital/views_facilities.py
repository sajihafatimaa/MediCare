"""Phase 3 & 4: Departments aur Rooms."""
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Department, Room, sync_room_status
from .serializers import DepartmentSerializer, RoomSerializer, RoomStatusSerializer
from .views_base import HospitalModelViewSet


class DepartmentViewSet(HospitalModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    entity_name = 'Department'
    search_fields = ['name', 'description', 'location']
    ordering_fields = ['id', 'name']
    filter_params = {'is_active': 'is_active'}


class RoomViewSet(HospitalModelViewSet):
    queryset = Room.objects.select_related('department')
    serializer_class = RoomSerializer
    entity_name = 'Room'
    search_fields = ['room_number', 'room_type', 'description']
    ordering_fields = ['id', 'room_number', 'floor', 'price_per_day']
    filter_params = {'status': 'status', 'room_type': 'room_type', 'floor': 'floor',
                     'department': 'department_id'}

    def _paginated(self, queryset):
        queryset = self.filter_queryset(queryset)
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @action(detail=False, methods=['get'])
    def available(self, request):
        """Wo rooms jin mein abhi bed khali hai."""
        return self._paginated(self.get_queryset().filter(status='Available'))

    @action(detail=False, methods=['get'])
    def occupied(self, request):
        return self._paginated(self.get_queryset().filter(status='Occupied'))

    @action(detail=True, methods=['post', 'patch'])
    def status(self, request, pk=None):
        """Room ko Available ya Maintenance mein daalna. (Occupied khud admissions se set hota hai.)"""
        room = self.get_object()
        serializer = RoomStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data['status']
        if new_status == 'Maintenance':
            if room.current_occupancy > 0:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({'status': 'Room has admitted patients; cannot set Maintenance.'})
            room.status = 'Maintenance'
            room.save(update_fields=['status', 'updated_at'])
        else:
            room.status = 'Available'
            room.save(update_fields=['status', 'updated_at'])
            sync_room_status(room)
        self.log('Updated', room, f' (status: {room.status})')
        return Response(self.get_serializer(room).data)
