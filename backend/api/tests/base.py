"""Shared fixtures and helpers for the API test suite."""

from datetime import date, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from api.models import (
    ApprovalStatus,
    Club,
    ClubMembership,
    Course,
    Enrollment,
    Event,
    EventParticipation,
    Hostel,
    Occupancy,
    Room,
    User,
)

PASSWORD = 'Str0ngTestPass!23'


class APITestBase(APITestCase):
    """
    Builds a small but complete world: one account of each user type, two
    students, a course, a hostel with three rooms, a club and both a future and
    a past event.
    """

    @classmethod
    def setUpTestData(cls):
        cls.developer = User.objects.create_superuser(
            id_no='DEV001', email='dev@campus.edu', name='Dev Admin', password=PASSWORD)
        cls.maintainer = User.objects.create_maintainer(
            id_no='MAINT001', email='maint@campus.edu', name='Maintainer', password=PASSWORD)
        cls.student = User.objects.create_user(
            id_no='2023A7PS0001G', email='student@campus.edu', name='Student One',
            password=PASSWORD, gender='male')
        cls.other_student = User.objects.create_user(
            id_no='2023A7PS0002G', email='other@campus.edu', name='Student Two',
            password=PASSWORD, gender='male')
        cls.female_student = User.objects.create_user(
            id_no='2023A7PS0003G', email='third@campus.edu', name='Student Three',
            password=PASSWORD, gender='female')
        # Gender is optional, so accounts predating the field must still work.
        cls.genderless_student = User.objects.create_user(
            id_no='2023A7PS0004G', email='fourth@campus.edu', name='Student Four',
            password=PASSWORD)

        cls.course = Course.objects.create(course_id='CS F211', course_name='Data Structures')
        cls.other_course = Course.objects.create(course_id='MATH F211', course_name='Mathematics III')

        cls.hostel = Hostel.objects.create(
            hostel_name='AH-1', location='BITS Goa', gender='boys')
        cls.room_a = Room.objects.create(hostel=cls.hostel, room_number='101')
        cls.room_b = Room.objects.create(hostel=cls.hostel, room_number='102')
        cls.room_c = Room.objects.create(hostel=cls.hostel, room_number='103')
        cls.other_hostel = Hostel.objects.create(
            hostel_name='DH-1', location='BITS Goa', gender='boys')
        cls.girls_hostel = Hostel.objects.create(
            hostel_name='CH-3', location='BITS Goa', gender='girls')
        cls.girls_room = Room.objects.create(hostel=cls.girls_hostel, room_number='301')
        cls.other_room = Room.objects.create(hostel=cls.other_hostel, room_number='201')

        cls.club = Club.objects.create(
            name='Coding Club', type='Technical', description='Hackathons and open source.')
        # Approved, so the student actually leads the club: leaders approve
        # join requests and own their club's events.
        ClubMembership.objects.create(
            user=cls.student, club=cls.club, role='leader',
            status=ApprovalStatus.APPROVED, decided_at=timezone.now())

        cls.future_event = Event.objects.create(
            club=cls.club, name='Hackathon', location='Lab 302',
            date_time=timezone.now() + timedelta(days=10))

        # Created in the future then backdated, because creating a past event
        # through the API is (correctly) rejected.
        cls.past_event = Event.objects.create(
            club=cls.club, name='Git Workshop', location='Lab 201',
            date_time=timezone.now() + timedelta(days=11))
        Event.objects.filter(pk=cls.past_event.pk).update(
            date_time=timezone.now() - timedelta(days=20))
        cls.past_event.refresh_from_db()

    def login(self, user):
        """Authenticate the shared client as `user`; returns the refresh token."""
        response = self.client.post(
            '/api/auth/token/', {'id_no': user.id_no, 'password': PASSWORD}, format='json')
        assert response.status_code == 200, response.data
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + response.data['access'])
        return response.data['refresh']

    def logout(self):
        self.client.credentials()

    # Convenience builders used by a few tests. These create *approved* records
    # by default -- pass status=ApprovalStatus.PENDING for an application.
    def enrol(self, user, course, status=ApprovalStatus.APPROVED):
        return Enrollment.objects.create(
            user=user, course=course, status=status,
            decided_at=timezone.now() if status != ApprovalStatus.PENDING else None)

    def add_member(self, user, club, role='member', status=ApprovalStatus.APPROVED):
        return ClubMembership.objects.create(
            user=user, club=club, role=role, status=status,
            decided_at=timezone.now() if status != ApprovalStatus.PENDING else None)

    def house(self, user, room, from_date=None):
        return Occupancy.objects.create(
            occupant=user, room=room, from_date=from_date or date.today())

    def register_for(self, user, event):
        return EventParticipation.objects.create(user=user, event=event)
