from rest_framework import serializers
from ..models import Club, ClubMembership, ApprovalStatus
from .user_serializers import UserSerializer


class ClubSerializer(serializers.ModelSerializer):
    """
    Basic club serializer
    """
    members_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Club
        fields = ['name', 'type', 'description', 'members_count']
    
    def get_members_count(self, obj):
        # Pending applicants are not members.
        return obj.approved_members.count()


class ClubMembershipSerializer(serializers.ModelSerializer):
    """
    Serializer for club memberships
    """
    user = UserSerializer(read_only=True)
    user_id = serializers.CharField(write_only=True)
    club = ClubSerializer(read_only=True)
    club_name = serializers.CharField(write_only=True)
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    decided_by_name = serializers.ReadOnlyField(source='decided_by.name')

    class Meta:
        model = ClubMembership
        fields = ['id', 'user', 'user_id', 'club', 'club_name', 'role', 'joined_date',
                  'status', 'status_display', 'decided_at', 'decided_by_name']
        read_only_fields = ['joined_date', 'decided_at']
    
    def create(self, validated_data):
        user_id = validated_data.pop('user_id')
        club_name = validated_data.pop('club_name')
        
        from ..models import User
        if User.objects.filter(id_no=user_id, user_type__in=User.STAFF_TYPES).exists():
            raise serializers.ValidationError(
                "Staff accounts are administrative and cannot join clubs.")

        # Check if an application already exists
        if ClubMembership.objects.filter(user_id=user_id, club__name=club_name).exists():
            raise serializers.ValidationError("User has already applied to this club.")
        
        membership = ClubMembership.objects.create(
            user_id=user_id,
            club_id=club_name,
            **validated_data
        )
        return membership


class ClubDetailSerializer(serializers.ModelSerializer):
    """
    Detailed club serializer with member information
    """
    memberships = serializers.SerializerMethodField()
    members_count = serializers.SerializerMethodField()

    class Meta:
        model = Club
        fields = ['name', 'type', 'description', 'members_count', 'memberships']

    def get_members_count(self, obj):
        # Pending applicants are not members.
        return obj.approved_members.count()

    def get_memberships(self, obj):
        # The member list shows approved members only; pending requests are
        # served separately to club leaders via /clubs/<name>/requests/.
        memberships = ClubMembership.objects.select_related('user', 'club').filter(
            club=obj, status=ApprovalStatus.APPROVED)
        return ClubMembershipSerializer(memberships, many=True).data


class UserClubsSerializer(serializers.ModelSerializer):
    """
    Serializer for listing user's club memberships
    """
    club = ClubSerializer()
    
    class Meta:
        model = ClubMembership
        fields = ['id', 'club', 'role', 'joined_date', 'status']