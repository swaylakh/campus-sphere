from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from ..models import (
    Event, EventParticipation, ClubMembership, ApprovalStatus, CLUB_ADMIN_ROLES,
)
from ..serializers.event_serializers import (
    EventSerializer, EventDetailSerializer, EventParticipationSerializer, UserEventsSerializer
)


def is_campus_admin(user):
    return getattr(user, 'user_type', None) in ('developer', 'maintainer')


def runs_club(user, club_name):
    """Approved leader or coordinator of the named club."""
    return ClubMembership.objects.filter(
        user=user, club_id=club_name,
        status=ApprovalStatus.APPROVED, role__in=CLUB_ADMIN_ROLES,
    ).exists()


class IsClubMemberOrReadOnly(permissions.BasePermission):
    """
    Only a club's leader or coordinator (or a campus admin) may create and
    manage that club's events. Ordinary members can read them like anyone else.
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True

        if is_campus_admin(request.user):
            return True

        # For create, the club must be one the user actually runs
        if view.action == 'create':
            club_name = request.data.get('club')
            return bool(club_name) and runs_club(request.user, club_name)

        return True  # Other actions checked with has_object_permission
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to admins or club members
        if is_campus_admin(request.user):
            return True

        # This permission guards both EventViewSet (obj is an Event) and
        # EventParticipationViewSet (obj is an EventParticipation, which has no
        # `club` of its own). Reading obj.club unconditionally raised an
        # AttributeError -> HTTP 500 when marking attendance as a non-admin.
        club = getattr(obj, 'club', None) or getattr(obj.event, 'club', None)
        if club is None:
            return False

        return runs_club(request.user, club.pk)


class EventViewSet(viewsets.ModelViewSet):
    """
    API endpoint for events
    """
    queryset = Event.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsClubMemberOrReadOnly]

    # Registering for an event is a POST, so IsClubMemberOrReadOnly's object
    # check rejected it with 403 unless the user already belonged to the
    # organising club. Events are open to the whole campus; the actions
    # themselves handle duplicate and past-event cases.
    SELF_SERVICE_ACTIONS = ('register', 'unregister')

    def get_permissions(self):
        if self.action in self.SELF_SERVICE_ACTIONS:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'retrieve' or self.action == 'participants':
            return EventDetailSerializer
        return EventSerializer
    
    def get_queryset(self):
        """
        Optionally filter events by club or date range
        """
        queryset = Event.objects.select_related('club')

        # Detail routes must be able to reach any event regardless of date --
        # otherwise the default future-only filter turns every past event's
        # detail page, and every attempt to mark attendance on it, into a 404.
        if self.action != 'list':
            return queryset

        # Filter by club
        club = self.request.query_params.get('club', None)
        if club is not None:
            queryset = queryset.filter(club__name=club)

        # Filter by date range (future events by default)
        from_date = self.request.query_params.get('from_date', None)
        to_date = self.request.query_params.get('to_date', None)
        include_past = self.request.query_params.get('include_past', '').lower() in (
            '1', 'true', 'yes'
        )

        if from_date is not None:
            queryset = queryset.filter(date_time__gte=from_date)
        elif not include_past:
            # By default, show future events
            queryset = queryset.filter(date_time__gte=timezone.now())

        if to_date is not None:
            queryset = queryset.filter(date_time__lte=to_date)

        # Order by date
        return queryset.order_by('date_time')
    
    @action(detail=True, methods=['get'])
    def participants(self, request, pk=None):
        """
        Returns the participants of an event
        """
        event = self.get_object()
        serializer = EventDetailSerializer(event)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def register(self, request, pk=None):
        """
        Registers the current user for an event
        """
        event = self.get_object()
        
        # Check if already registered
        if EventParticipation.objects.filter(user=request.user, event=event).exists():
            return Response(
                {"detail": "You are already registered for this event."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if event is in the past
        if event.date_time < timezone.now():
            return Response(
                {"detail": "Cannot register for past events."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create participation
        participation = EventParticipation.objects.create(user=request.user, event=event)
        serializer = EventParticipationSerializer(participation)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def unregister(self, request, pk=None):
        """
        Unregisters the current user from an event
        """
        event = self.get_object()
        
        # Check if registered
        try:
            participation = EventParticipation.objects.get(user=request.user, event=event)
        except EventParticipation.DoesNotExist:
            return Response(
                {"detail": "You are not registered for this event."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if event is in the past
        if event.date_time < timezone.now():
            return Response(
                {"detail": "Cannot unregister from past events."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Delete participation
        participation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventParticipationViewSet(viewsets.ModelViewSet):
    """
    API endpoint for event participations
    """
    queryset = EventParticipation.objects.all()
    serializer_class = EventParticipationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filter participations by user or event
        """
        queryset = EventParticipation.objects.all()
        
        user_id = self.request.query_params.get('user', None)
        event_id = self.request.query_params.get('event', None)
        
        if user_id is not None:
            queryset = queryset.filter(user__id_no=user_id)
        
        if event_id is not None:
            queryset = queryset.filter(event_id=event_id)
            
        # Regular users can only see their own participations
        if self.request.user.user_type not in ['developer', 'maintainer']:
            queryset = queryset.filter(user=self.request.user)
            
        return queryset
    
    def get_permissions(self):
        """
        Custom permissions:
        - Only admins or event organizers can update participation (e.g., mark as attended)
        """
        if self.action in ['update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, IsClubMemberOrReadOnly]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    @action(detail=False, methods=['get'])
    def my_events(self, request):
        """
        Returns the events that the current user is registered for
        """
        participations = EventParticipation.objects.filter(user=request.user)
        serializer = UserEventsSerializer(participations, many=True)
        return Response(serializer.data)