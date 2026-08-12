from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from ..models import Club, ClubMembership, User, ApprovalStatus, CLUB_ADMIN_ROLES
from ..serializers.club_serializers import (
    ClubSerializer, ClubDetailSerializer, ClubMembershipSerializer, UserClubsSerializer
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to create/edit clubs
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Write permissions are only allowed to admins
        return request.user.user_type in ['developer', 'maintainer']


def is_campus_admin(user):
    return getattr(user, 'user_type', None) in ('developer', 'maintainer')


def can_run_club(user, club):
    """A club's approved leader/coordinator, or any campus admin."""
    return is_campus_admin(user) or club.is_run_by(user)


class IsClubLeaderOrAdmin(permissions.BasePermission):
    """
    Custom permission to allow club leaders to edit their club info
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True

        club = obj if isinstance(obj, Club) else obj.club
        return can_run_club(request.user, club)


class ClubViewSet(viewsets.ModelViewSet):
    """
    API endpoint for clubs
    """
    queryset = Club.objects.all()
    # The primary key is a free-text club name. DRF's default lookup regex is
    # [^/.]+, which makes any club with a dot in its name unreachable by URL.
    lookup_value_regex = '[^/]+'

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            # Deleting a club is admin-only; it used to be open to club leaders.
            permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
        elif self.action in ['join', 'leave', 'members']:
            # Joining and leaving are POSTs, so IsClubLeaderOrAdmin's object
            # check rejected them with 403 for anyone who was not already a
            # leader -- i.e. for everyone who might want to join. The `members`
            # action does its own leader check on POST.
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticated, IsClubLeaderOrAdmin]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action == 'retrieve' or self.action == 'members':
            return ClubDetailSerializer
        return ClubSerializer

    @action(detail=True, methods=['get', 'post'])
    def members(self, request, pk=None):
        """
        GET  -> the club and its members.
        POST -> add a member by `user_id` (club leaders and admins only).
        """
        club = self.get_object()

        if request.method == 'GET':
            return Response(ClubDetailSerializer(club).data)

        if not IsClubLeaderOrAdmin().has_object_permission(request, self, club):
            return Response(
                {"detail": "Only club leaders and admins can add members."},
                status=status.HTTP_403_FORBIDDEN,
            )

        user_id = request.data.get('user_id')
        if not user_id:
            return Response({"detail": "user_id is required."},
                            status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(id_no=user_id).first() or \
            User.objects.filter(email__iexact=user_id).first()
        if user is None:
            return Response({"detail": "No user with that ID number or email."},
                            status=status.HTTP_404_NOT_FOUND)
        if user.is_campus_staff:
            return Response(
                {"detail": "Staff accounts are administrative and cannot join clubs."},
                status=status.HTTP_400_BAD_REQUEST)

        # A leader adding someone directly is itself the approval.
        membership, created = ClubMembership.objects.get_or_create(
            user=user, club=club,
            defaults={
                'role': request.data.get('role', 'member'),
                'status': ApprovalStatus.APPROVED,
                'decided_at': timezone.now(),
                'decided_by': request.user,
            },
        )
        if not created:
            if membership.is_approved:
                return Response({"detail": f"{user.name} is already a member of this club."},
                                status=status.HTTP_400_BAD_REQUEST)
            # They had already applied -- treat this as approving that request.
            membership.approve(by=request.user)

        return Response(ClubMembershipSerializer(membership).data,
                        status=status.HTTP_201_CREATED)


    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        """
        Applies the current user to a club.

        This creates a PENDING request; the club's leader or coordinator (or a
        campus admin) decides on it. A rejected application may be resubmitted.
        """
        if request.user.is_campus_staff:
            return Response(
                {"detail": "Staff accounts are administrative and cannot join clubs."},
                status=status.HTTP_403_FORBIDDEN)

        club = self.get_object()

        existing = ClubMembership.objects.filter(user=request.user, club=club).first()
        if existing:
            if existing.status == ApprovalStatus.REJECTED:
                existing.status = ApprovalStatus.PENDING
                existing.decided_at = None
                existing.decided_by = None
                existing.save(update_fields=['status', 'decided_at', 'decided_by'])
                return Response(ClubMembershipSerializer(existing).data,
                                status=status.HTTP_201_CREATED)
            message = ("You are already a member of this club."
                       if existing.is_approved
                       else "You have already applied to this club.")
            return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)

        membership = ClubMembership.objects.create(user=request.user, club=club)
        serializer = ClubMembershipSerializer(membership)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        """
        Leaves the club, or withdraws a pending application.
        """
        club = self.get_object()

        try:
            membership = ClubMembership.objects.get(user=request.user, club=club)
        except ClubMembership.DoesNotExist:
            return Response(
                {"detail": "You are not a member of this club."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # The last leader must hand over first, or the club is left with nobody
        # who can approve new members.
        if membership.is_approved and membership.role == 'leader':
            other_leaders = club.leadership().exclude(user=request.user)
            if not other_leaders.exists():
                return Response(
                    {"detail": "As the only leader, you must transfer leadership before leaving."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'], url_path='requests')
    def requests(self, request, pk=None):
        """Pending join requests (club leaders and campus admins only)."""
        club = self.get_object()
        if not can_run_club(request.user, club):
            return Response({"detail": "Only club leaders can view join requests."},
                            status=status.HTTP_403_FORBIDDEN)
        pending = ClubMembership.objects.select_related('user').filter(
            club=club, status=ApprovalStatus.PENDING)
        return Response(ClubMembershipSerializer(pending, many=True).data)

    @action(detail=True, methods=['post'], url_path='transfer_leadership')
    def transfer_leadership(self, request, pk=None):
        """
        Hands leadership to another approved member.

        The outgoing leader stays in the club as a regular member, so the club
        is never left without someone who can approve requests.
        """
        club = self.get_object()
        if not can_run_club(request.user, club):
            return Response({"detail": "Only a club leader or an admin can transfer leadership."},
                            status=status.HTTP_403_FORBIDDEN)

        user_id = request.data.get('user_id')
        if not user_id:
            return Response({"detail": "user_id is required."},
                            status=status.HTTP_400_BAD_REQUEST)

        target = ClubMembership.objects.filter(
            club=club, user__id_no=user_id, status=ApprovalStatus.APPROVED).first()
        if target is None:
            return Response(
                {"detail": "That user is not an approved member of this club."},
                status=status.HTTP_404_NOT_FOUND)
        if target.role == 'leader':
            return Response({"detail": "That member is already the leader."},
                            status=status.HTTP_400_BAD_REQUEST)

        outgoing = ClubMembership.objects.filter(
            club=club, role='leader', status=ApprovalStatus.APPROVED
        ).exclude(pk=target.pk)
        outgoing.update(role='member')

        target.role = 'leader'
        target.save(update_fields=['role'])

        return Response(ClubMembershipSerializer(target).data)


class ClubMembershipViewSet(viewsets.ModelViewSet):
    """
    API endpoint for club memberships
    """
    queryset = ClubMembership.objects.all()
    serializer_class = ClubMembershipSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filter memberships by user or club
        """
        queryset = ClubMembership.objects.select_related('user', 'club')

        user_id = self.request.query_params.get('user', None)
        club_name = self.request.query_params.get('club', None)
        
        if user_id is not None:
            queryset = queryset.filter(user__id_no=user_id)
        
        if club_name is not None:
            queryset = queryset.filter(club__name=club_name)
            
        # Regular users see their own memberships, plus every membership of any
        # club they run -- without this a leader could not fetch, and therefore
        # could not approve, another student's request.
        user = self.request.user
        if not is_campus_admin(user):
            led_clubs = ClubMembership.objects.filter(
                user=user, status=ApprovalStatus.APPROVED, role__in=CLUB_ADMIN_ROLES
            ).values_list('club', flat=True)
            queryset = queryset.filter(Q(user=user) | Q(club__in=led_clubs))

        return queryset
    
    def get_permissions(self):
        """
        Custom permissions:
        - Regular users can only update their own role if they're a leader
        - Only admins can create, delete, or update other users' memberships
        """
        if self.action in ['create', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, IsClubLeaderOrAdmin]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    @action(detail=False, methods=['get'])
    def my_clubs(self, request):
        """
        The current user's club memberships, including pending applications so
        the UI can show an "Applied" state.
        """
        memberships = ClubMembership.objects.select_related('club').filter(user=request.user)
        serializer = UserClubsSerializer(memberships, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """
        Join requests awaiting a decision, across every club the user runs.
        Campus admins see all of them.
        """
        queryset = ClubMembership.objects.select_related('user', 'club').filter(
            status=ApprovalStatus.PENDING)
        if not is_campus_admin(request.user):
            led = ClubMembership.objects.filter(
                user=request.user, status=ApprovalStatus.APPROVED,
                role__in=CLUB_ADMIN_ROLES).values_list('club', flat=True)
            queryset = queryset.filter(club__in=led)
        return Response(ClubMembershipSerializer(queryset, many=True).data)

    def _decide(self, request, decision):
        membership = self.get_object()
        if not can_run_club(request.user, membership.club):
            return Response(
                {"detail": "Only a club leader or an admin can decide join requests."},
                status=status.HTTP_403_FORBIDDEN)
        if membership.status == decision:
            return Response({"detail": f"This request is already {decision}."},
                            status=status.HTTP_400_BAD_REQUEST)
        membership.decide(decision, by=request.user)
        return Response(ClubMembershipSerializer(membership).data)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._decide(request, ApprovalStatus.APPROVED)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._decide(request, ApprovalStatus.REJECTED)