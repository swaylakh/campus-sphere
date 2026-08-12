from django.db.models import Count, Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from ..models import Hostel, Room, Occupancy, User
from ..serializers.hostel_serializers import (
    HostelSerializer, HostelDetailSerializer, RoomSerializer,
    RoomWithOccupantsSerializer, OccupancySerializer
)

# Residents per room. Kept here rather than on Room because the schema has no
# per-room capacity column; make it a field if rooms ever differ in size.
ROOM_CAPACITY = 2


def is_hostel_admin(user):
    """
    Rooms are allocated by the campus administration. Students see their own
    allocation but never choose or change it.
    """
    return getattr(user, 'user_type', None) in ('developer', 'maintainer')


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to create/edit hostels and rooms
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Write permissions are only allowed to admins
        return request.user.user_type in ['developer', 'maintainer']


class HostelViewSet(viewsets.ModelViewSet):
    """
    API endpoint for hostels
    """
    queryset = Hostel.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    # These are POSTs, so the class-level IsAdminOrReadOnly would reject them
    # before each action's own inline admin check could run and return a
    # meaningful message. The actions themselves are the authoritative gate.
    ADMIN_ACTIONS = ('assign', 'unassign', 'bulk_assign', 'create_rooms')

    def get_permissions(self):
        if self.action in self.ADMIN_ACTIONS:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'retrieve' or self.action == 'rooms':
            return HostelDetailSerializer
        return HostelSerializer
    
    @action(detail=False, methods=['get'], url_path='my_hostel')
    def my_hostel(self, request):
        """
        The hostel the requesting user currently lives in, plus their room.

        Only active occupancies count -- this used to take the first occupancy
        row of any age, so a student who had moved out still looked assigned.
        """
        occupancy = Occupancy.active_for(request.user)

        if occupancy and occupancy.room and occupancy.room.hostel:
            data = HostelSerializer(occupancy.room.hostel).data
            data['room_id'] = occupancy.room_id
            data['room_number'] = occupancy.room.room_number
            data['from_date'] = occupancy.from_date
            return Response(data)

        return Response(
            {"detail": "Hostel not found for user"},
            status=status.HTTP_404_NOT_FOUND,
        )

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """
        Allocate a room in this hostel to a student.

        Rooms are allocated by the campus administration, not chosen by
        students, so this is admin-only. Reassignment is allowed: the previous
        occupancy is closed rather than rejected.
        """
        if not is_hostel_admin(request.user):
            return Response(
                {"detail": "Hostel rooms are allocated by the campus administration."},
                status=status.HTTP_403_FORBIDDEN,
            )

        hostel = self.get_object()
        target_id = request.data.get('user_id')
        if not target_id:
            return Response({"detail": "user_id is required."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            target = User.objects.get(id_no=target_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found."},
                            status=status.HTTP_404_NOT_FOUND)

        if target.is_campus_staff:
            return Response(
                {"detail": "Staff accounts are administrative and cannot be given a hostel room."},
                status=status.HTTP_400_BAD_REQUEST)

        if not hostel.accepts(target):
            return Response(
                {"detail": f"{hostel.hostel_name} is a "
                           f"{hostel.get_gender_display().lower()} and cannot house this student."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        room_id = request.data.get('room_id')
        if room_id:
            room = Room.objects.filter(id=room_id, hostel=hostel).first()
            if room is None:
                return Response({"detail": "Room not found in this hostel."},
                                status=status.HTTP_404_NOT_FOUND)
        else:
            room = self._first_room_with_space(hostel)
            if room is None:
                return Response(
                    {"detail": "This hostel has no rooms with space available."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        occupancy = Occupancy.assign(target, room)
        return Response(OccupancySerializer(occupancy).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def unassign(self, request, pk=None):
        """
        End a student's occupancy in this hostel. Admin-only, for the same
        reason as `assign`: students do not move themselves in or out.
        """
        if not is_hostel_admin(request.user):
            return Response(
                {"detail": "Hostel rooms are allocated by the campus administration."},
                status=status.HTTP_403_FORBIDDEN,
            )

        hostel = self.get_object()
        target_id = request.data.get('user_id')
        if not target_id:
            return Response({"detail": "user_id is required."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            target = User.objects.get(id_no=target_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found."},
                            status=status.HTTP_404_NOT_FOUND)

        current = Occupancy.active_for(target)
        if current is None:
            return Response({"detail": "User is not assigned to a hostel room."},
                            status=status.HTTP_400_BAD_REQUEST)
        if current.room.hostel_id != hostel.id:
            return Response({"detail": "User is not assigned to this hostel."},
                            status=status.HTTP_400_BAD_REQUEST)

        Occupancy.release(target)
        return Response({"detail": "Hostel assignment ended."})

    @staticmethod
    def _first_room_with_space(hostel, capacity=ROOM_CAPACITY):
        """Lowest-numbered room in the hostel with fewer than `capacity` residents."""
        rooms = hostel.rooms.annotate(
            active_occupants=Count('occupants', filter=Q(occupants__to_date__isnull=True))
        ).filter(active_occupants__lt=capacity).order_by('room_number')
        return rooms.first()

    @action(detail=True, methods=['get'])
    def rooms(self, request, pk=None):
        """
        Returns the rooms in a hostel
        """
        hostel = self.get_object()
        serializer = HostelDetailSerializer(hostel)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def bulk_assign(self, request, pk=None):
        """
        Bulk assign students to a hostel room (admin only)
        """
        if request.user.user_type not in ['developer', 'maintainer']:
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN
            )
            
        hostel = self.get_object()
        user_ids = request.data.get('user_ids', [])
        room_id = request.data.get('room_id')
        
        if not user_ids:
            return Response(
                {"detail": "No user IDs provided."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not room_id:
            return Response(
                {"detail": "Room ID is required."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            room = Room.objects.get(id=room_id, hostel=hostel)
        except Room.DoesNotExist:
            return Response(
                {"detail": "Room not found in this hostel."},
                status=status.HTTP_404_NOT_FOUND
            )
            
        results = {'success': [], 'failed': []}
        
        for user_id in user_ids:
            try:
                # Check if user exists
                user = User.objects.get(id_no=user_id)

                if user.is_campus_staff:
                    results['failed'].append({
                        'user_id': user_id,
                        'reason': 'Staff accounts cannot be given a hostel room',
                    })
                    continue

                if not hostel.accepts(user):
                    results['failed'].append({
                        'user_id': user_id,
                        'reason': f"{hostel.hostel_name} is a "
                                  f"{hostel.get_gender_display().lower()}",
                    })
                    continue

                # Closes any previous occupancy first. Doing this by hand used to
                # fail: Occupancy.occupant was the primary key, so creating the
                # replacement row raised a duplicate-key IntegrityError that was
                # swallowed into results['failed'].
                Occupancy.assign(user, room)

                results['success'].append({
                    'user_id': user_id,
                    'name': user.name,
                    'room': room.room_number
                })
                
            except User.DoesNotExist:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': 'User not found'
                })
            except Exception as e:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': str(e)
                })
        
        return Response(results)

    @action(detail=True, methods=['get'])
    def residents(self, request, pk=None):
        """
        Returns all residents of a hostel
        """
        hostel = self.get_object()
        
        # Get all active occupancies in this hostel
        occupancies = Occupancy.objects.filter(
            room__hostel=hostel,
            to_date__isnull=True
        ).select_related('occupant', 'room')
        
        # Extract user data with proper error handling
        residents = []
        for occ in occupancies:
            try:
                residents.append({
                    'id_no': occ.occupant.id_no,
                    'name': occ.occupant.name,
                    'email': occ.occupant.email,
                    'room_number': occ.room.room_number,
                    'room_id': occ.room.id
                })
            except AttributeError:
                # Handle case where relationship has missing attributes
                continue
        
        return Response(residents)

    @action(detail=True, methods=['post'])
    def create_rooms(self, request, pk=None):
        """
        Create multiple rooms for a hostel at once (admin only)
        """
        if request.user.user_type not in ['developer', 'maintainer']:
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN
            )
            
        hostel = self.get_object()
        room_count = request.data.get('room_count', 0)
        starting_number = request.data.get('starting_number', 1)
        
        if room_count <= 0:
            return Response(
                {"detail": "Invalid room count."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        created_rooms = []
        
        for i in range(room_count):
            room_number = str(starting_number + i)
            room, created = Room.objects.get_or_create(
                hostel=hostel,
                room_number=room_number
            )
            created_rooms.append({
                'id': room.id,
                'room_number': room.room_number,
                'created': created
            })
        
        return Response({
            'created_rooms': created_rooms
        })


class RoomViewSet(viewsets.ModelViewSet):
    """
    API endpoint for hostel rooms
    """
    queryset = Room.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
    
    def get_serializer_class(self):
        if self.action == 'retrieve' or self.action == 'occupants':
            return RoomWithOccupantsSerializer
        return RoomSerializer
    
    def get_queryset(self):
        """
        Optionally filter rooms by hostel
        """
        queryset = Room.objects.all()
        hostel_id = self.request.query_params.get('hostel', None)
        if hostel_id is not None:
            queryset = queryset.filter(hostel_id=hostel_id)
        return queryset
    
    @action(detail=True, methods=['get'])
    def occupants(self, request, pk=None):
        """
        Returns the occupants of a room
        """
        room = self.get_object()
        serializer = RoomWithOccupantsSerializer(room)
        return Response(serializer.data)


class OccupancyViewSet(viewsets.ModelViewSet):
    """
    API endpoint for room occupancies
    """
    queryset = Occupancy.objects.all()
    serializer_class = OccupancySerializer
    
    def get_permissions(self):
        """
        Custom permissions:
        - Regular users can only view their own occupancy
        - Only admins can create, update, or delete occupancies
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """
        This view should return:
        - All occupancies for admins
        - Only the user's own occupancy for regular users
        """
        user = self.request.user
        queryset = Occupancy.objects.select_related('occupant', 'room__hostel')
        if user.user_type in ['developer', 'maintainer']:
            return queryset
        return queryset.filter(occupant=user)