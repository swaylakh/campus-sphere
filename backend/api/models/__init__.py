# Import all models to make them available from api.models
from .user import User
from .course import Course, Enrollment  # Make sure Enrollment is imported here
from .hostel import Hostel, Room, Occupancy
from .club import Club, ClubMembership
from .event import Event, EventParticipation

# Export all models
__all__ = [
    'User',
    'Course', 'Enrollment',
    'Hostel', 'Room', 'Occupancy',
    'Club', 'ClubMembership',
    'Event', 'EventParticipation',
]
