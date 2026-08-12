from rest_framework import serializers
from ..models import Hostel, Room, Occupancy
from .user_serializers import UserSerializer


class RoomSerializer(serializers.ModelSerializer):
    """
    Serializer for hostel rooms
    """
    hostel_name = serializers.ReadOnlyField(source='hostel.hostel_name')
    occupants_count = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'hostel', 'hostel_name', 'room_number', 'occupants_count']

    def get_occupants_count(self, obj):
        # Only current residents count towards occupancy.
        return obj.occupants.filter(to_date__isnull=True).count()


class HostelSerializer(serializers.ModelSerializer):
    """
    Basic hostel serializer.

    `total_rooms` is derived from the Room rows rather than stored, so it can no
    longer drift from `rooms_count`. `initial_rooms` is a create-time
    convenience that replaces the old hardcoded "room 101" side effect.
    """
    rooms_count = serializers.SerializerMethodField()
    total_rooms = serializers.IntegerField(read_only=True)
    initial_rooms = serializers.IntegerField(
        write_only=True, required=False, min_value=0, max_value=500,
        help_text='Create this many rooms, numbered from 101, alongside the hostel.',
    )

    class Meta:
        model = Hostel
        fields = ['id', 'hostel_name', 'location', 'gender', 'total_rooms',
                  'rooms_count', 'initial_rooms']

    def get_rooms_count(self, obj):
        return obj.rooms.count()

    def create(self, validated_data):
        initial_rooms = validated_data.pop('initial_rooms', 0)
        hostel = super().create(validated_data)
        if initial_rooms:
            Room.objects.bulk_create([
                Room(hostel=hostel, room_number=str(101 + offset))
                for offset in range(initial_rooms)
            ])
        return hostel


class HostelDetailSerializer(serializers.ModelSerializer):
    """
    Detailed hostel serializer with rooms
    """
    rooms = RoomSerializer(many=True, read_only=True)
    total_rooms = serializers.IntegerField(read_only=True)

    class Meta:
        model = Hostel
        fields = ['id', 'hostel_name', 'location', 'gender', 'total_rooms', 'rooms']


class OccupancySerializer(serializers.ModelSerializer):
    """
    Serializer for room occupancy
    """
    occupant = UserSerializer(read_only=True)
    occupant_id = serializers.CharField(write_only=True)
    room = RoomSerializer(read_only=True)
    room_id = serializers.IntegerField(write_only=True)
    hostel_id = serializers.ReadOnlyField(source='room.hostel_id')
    hostel_name = serializers.ReadOnlyField(source='room.hostel.hostel_name')
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Occupancy
        fields = ['id', 'occupant', 'occupant_id', 'room', 'room_id',
                  'hostel_id', 'hostel_name', 'from_date', 'to_date', 'is_active']

    def get_is_active(self, obj):
        return obj.to_date is None

    def validate_occupant_id(self, value):
        from ..models import User
        if not User.objects.filter(id_no=value).exists():
            raise serializers.ValidationError('No user with that ID number.')
        return value

    def validate_room_id(self, value):
        if not Room.objects.filter(id=value).exists():
            raise serializers.ValidationError('No room with that ID.')
        return value

    def create(self, validated_data):
        from ..models import User

        occupant = User.objects.get(id_no=validated_data.pop('occupant_id'))
        room = Room.objects.get(id=validated_data.pop('room_id'))
        if occupant.is_campus_staff:
            raise serializers.ValidationError(
                'Staff accounts are administrative and cannot be given a hostel room.')
        if not room.hostel.accepts(occupant):
            raise serializers.ValidationError(
                f'{room.hostel.hostel_name} is a '
                f'{room.hostel.get_gender_display().lower()} and cannot house this student.')
        # Reassignment closes the previous occupancy rather than failing, which
        # is what the old "user already has an active assignment" error did.
        return Occupancy.assign(occupant, room, from_date=validated_data.get('from_date'))


class RoomWithOccupantsSerializer(serializers.ModelSerializer):
    """
    Room serializer with occupant details
    """
    hostel_name = serializers.ReadOnlyField(source='hostel.hostel_name')
    occupants = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'hostel', 'hostel_name', 'room_number', 'occupants']

    def get_occupants(self, obj):
        # Get active occupancies (to_date is null)
        active_occupancies = obj.occupants.filter(to_date__isnull=True)
        return OccupancySerializer(active_occupancies, many=True).data
