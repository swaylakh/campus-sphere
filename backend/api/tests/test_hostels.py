"""
Hostels, rooms and occupancy.

The headline regression: Occupancy.occupant used to be a
OneToOneField(primary_key=True), so a user could only ever have one occupancy
row. Closing the old one and creating a replacement raised a duplicate-key
IntegrityError that bulk_assign swallowed into results['failed'], meaning room
reassignment silently failed every single time.
"""

from datetime import date, timedelta

from django.core.exceptions import ValidationError

from api.models import Occupancy, Room

from .base import APITestBase


class HostelReadTests(APITestBase):

    def test_list_and_retrieve(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/hostels/').status_code, 200)

        response = self.client.get(f'/api/hostels/{self.hostel.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['hostel_name'], 'AH-1')

    def test_total_rooms_is_derived_from_actual_rooms(self):
        """It used to be a stored column set by hand and never reconciled."""
        self.login(self.student)
        response = self.client.get(f'/api/hostels/{self.hostel.id}/')
        self.assertEqual(response.data['total_rooms'], 3)

        Room.objects.create(hostel=self.hostel, room_number='104')
        response = self.client.get(f'/api/hostels/{self.hostel.id}/')
        self.assertEqual(response.data['total_rooms'], 4)

    def test_rooms_and_residents_actions(self):
        self.house(self.student, self.room_a)
        self.login(self.student)

        rooms = self.client.get(f'/api/hostels/{self.hostel.id}/rooms/')
        self.assertEqual(rooms.status_code, 200)
        self.assertEqual(len(rooms.data['rooms']), 3)

        residents = self.client.get(f'/api/hostels/{self.hostel.id}/residents/')
        self.assertEqual(residents.status_code, 200)
        self.assertEqual([r['id_no'] for r in residents.data], [self.student.id_no])

    def test_residents_excludes_people_who_moved_out(self):
        occupancy = self.house(self.student, self.room_a,
                              from_date=date.today() - timedelta(days=100))
        occupancy.to_date = date.today() - timedelta(days=1)
        occupancy.save()

        self.login(self.student)
        response = self.client.get(f'/api/hostels/{self.hostel.id}/residents/')
        self.assertEqual(response.data, [])


class MyHostelTests(APITestBase):

    def test_returns_404_when_unassigned(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/hostels/my_hostel/').status_code, 404)

    def test_returns_hostel_and_room_when_assigned(self):
        self.house(self.student, self.room_b)
        self.login(self.student)

        response = self.client.get('/api/hostels/my_hostel/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], self.hostel.id)
        self.assertEqual(response.data['room_number'], '102')

    def test_ignores_occupancies_the_user_has_left(self):
        """It used to take the first occupancy of any age, so a student who had
        moved out still looked assigned."""
        occupancy = self.house(self.student, self.room_a,
                               from_date=date.today() - timedelta(days=90))
        occupancy.to_date = date.today() - timedelta(days=2)
        occupancy.save()

        self.login(self.student)
        self.assertEqual(self.client.get('/api/hostels/my_hostel/').status_code, 404)


class SelfServiceAssignmentTests(APITestBase):
    """POST /hostels/{id}/assign|unassign/ did not exist; the UI called them anyway."""

    def test_assign_creates_an_occupancy(self):
        self.login(self.student)
        response = self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/', {'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            Occupancy.objects.filter(occupant=self.student, to_date__isnull=True).count(), 1)

    def test_assign_without_a_room_picks_one_with_space(self):
        self.login(self.student)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/assign/', {}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Occupancy.active_for(self.student).room.hostel_id, self.hostel.id)

    def test_reassignment_closes_the_previous_occupancy(self):
        """The core regression. Two rows in history, exactly one active."""
        self.login(self.student)

        first = self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/', {'room_id': self.room_a.id}, format='json')
        self.assertEqual(first.status_code, 201)

        second = self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/', {'room_id': self.room_b.id}, format='json')
        self.assertEqual(second.status_code, 201, second.data)

        occupancies = Occupancy.objects.filter(occupant=self.student)
        self.assertEqual(occupancies.count(), 2)
        self.assertEqual(occupancies.filter(to_date__isnull=True).count(), 1)
        self.assertEqual(Occupancy.active_for(self.student).room_id, self.room_b.id)

    def test_can_move_between_hostels(self):
        self.login(self.student)
        self.client.post(f'/api/hostels/{self.hostel.id}/assign/',
                         {'room_id': self.room_a.id}, format='json')
        response = self.client.post(f'/api/hostels/{self.other_hostel.id}/assign/',
                                    {'room_id': self.other_room.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Occupancy.active_for(self.student).room.hostel_id, self.other_hostel.id)

    def test_unassign_ends_the_occupancy(self):
        self.house(self.student, self.room_a)
        self.login(self.student)

        response = self.client.post(f'/api/hostels/{self.hostel.id}/unassign/', {}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNone(Occupancy.active_for(self.student))
        self.assertEqual(self.client.get('/api/hostels/my_hostel/').status_code, 404)

    def test_unassign_when_not_assigned_is_a_400(self):
        self.login(self.student)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.hostel.id}/unassign/', {}, format='json').status_code, 400)

    def test_unassign_from_the_wrong_hostel_is_a_400(self):
        self.house(self.student, self.room_a)
        self.login(self.student)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.other_hostel.id}/unassign/', {}, format='json').status_code, 400)

    def test_student_cannot_assign_another_student(self):
        self.login(self.student)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/assign/', {
            'user_id': self.other_student.id_no, 'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(Occupancy.active_for(self.other_student))

    def test_admin_can_assign_another_student(self):
        self.login(self.maintainer)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/assign/', {
            'user_id': self.other_student.id_no, 'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNotNone(Occupancy.active_for(self.other_student))

    def test_assign_to_a_room_in_another_hostel_is_a_404(self):
        self.login(self.student)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/',
            {'room_id': self.other_room.id}, format='json').status_code, 404)


class GenderRuleTests(APITestBase):
    """Hostels at BITS Goa are single-gender: CH3-CH7 house women, the rest men."""

    def test_student_cannot_assign_to_a_hostel_of_the_other_gender(self):
        self.login(self.student)  # male
        response = self.client.post(
            f'/api/hostels/{self.girls_hostel.id}/assign/',
            {'room_id': self.girls_room.id}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn("girls' hostel", str(response.data).lower())
        self.assertIsNone(Occupancy.active_for(self.student))

    def test_student_can_assign_to_a_matching_hostel(self):
        self.login(self.female_student)
        response = self.client.post(
            f'/api/hostels/{self.girls_hostel.id}/assign/',
            {'room_id': self.girls_room.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_admin_cannot_override_the_gender_rule(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/hostels/{self.girls_hostel.id}/assign/',
            {'user_id': self.student.id_no, 'room_id': self.girls_room.id}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_bulk_assign_reports_ineligible_students_instead_of_housing_them(self):
        self.login(self.maintainer)
        response = self.client.post(f'/api/hostels/{self.girls_hostel.id}/bulk_assign/', {
            'user_ids': [self.female_student.id_no, self.student.id_no],
            'room_id': self.girls_room.id,
        }, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([s['user_id'] for s in response.data['success']],
                         [self.female_student.id_no])
        self.assertEqual([f['user_id'] for f in response.data['failed']],
                         [self.student.id_no])

    def test_users_without_a_recorded_gender_are_not_locked_out(self):
        """The field is optional, so accounts predating it must still work."""
        self.login(self.maintainer)  # created without a gender
        response = self.client.post(
            f'/api/hostels/{self.girls_hostel.id}/assign/',
            {'room_id': self.girls_room.id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_serializer_rejects_a_mismatched_occupancy(self):
        self.login(self.maintainer)
        response = self.client.post('/api/occupancies/', {
            'occupant_id': self.student.id_no,
            'room_id': self.girls_room.id,
            'from_date': str(date.today()),
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_hostel_gender_is_exposed_to_the_client(self):
        self.login(self.student)
        response = self.client.get(f'/api/hostels/{self.girls_hostel.id}/')
        self.assertEqual(response.data['gender'], 'girls')


class BulkAssignTests(APITestBase):

    def test_requires_admin(self):
        self.login(self.student)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/bulk_assign/', {
            'user_ids': [self.student.id_no], 'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_bulk_assign_succeeds_for_already_housed_students(self):
        """Previously every one of these landed in results['failed']."""
        self.house(self.student, self.room_a)
        self.house(self.other_student, self.room_a)

        self.login(self.maintainer)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/bulk_assign/', {
            'user_ids': [self.student.id_no, self.other_student.id_no],
            'room_id': self.room_c.id,
        }, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['success']), 2, response.data)
        self.assertEqual(response.data['failed'], [])

        for user in (self.student, self.other_student):
            self.assertEqual(Occupancy.active_for(user).room_id, self.room_c.id)
            self.assertEqual(Occupancy.objects.filter(occupant=user).count(), 2)

    def test_unknown_user_is_reported_not_crashed(self):
        self.login(self.maintainer)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/bulk_assign/', {
            'user_ids': ['NOPE001'], 'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['failed']), 1)
        self.assertEqual(response.data['failed'][0]['reason'], 'User not found')


class CreateRoomsTests(APITestBase):

    def test_requires_admin(self):
        self.login(self.student)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.hostel.id}/create_rooms/',
            {'room_count': 2, 'starting_number': 200}, format='json').status_code, 403)

    def test_admin_creates_rooms(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/hostels/{self.hostel.id}/create_rooms/',
            {'room_count': 3, 'starting_number': 200}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['created_rooms']), 3)
        self.assertTrue(Room.objects.filter(hostel=self.hostel, room_number='202').exists())


class HostelCreationTests(APITestBase):

    def test_create_no_longer_invents_a_room_101(self):
        """perform_create used to always create a hardcoded room "101"."""
        self.login(self.maintainer)
        response = self.client.post('/api/hostels/', {
            'hostel_name': 'Empty Bhawan', 'location': 'West', 'warden': 'Dr. Y'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['total_rooms'], 0)

    def test_initial_rooms_creates_that_many_rooms(self):
        self.login(self.maintainer)
        response = self.client.post('/api/hostels/', {
            'hostel_name': 'Stocked Bhawan', 'location': 'West',
            'warden': 'Dr. Y', 'initial_rooms': 5}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['rooms_count'], 5)


class OccupancyModelTests(APITestBase):
    """The one-active-room rule is enforced in Python because MariaDB ignores
    conditional unique constraints."""

    def test_cannot_create_a_second_active_occupancy_directly(self):
        self.house(self.student, self.room_a)
        with self.assertRaises(ValidationError):
            Occupancy.objects.create(
                occupant=self.student, room=self.room_b, from_date=date.today())

    def test_assign_helper_is_idempotent_for_the_same_room(self):
        first = Occupancy.assign(self.student, self.room_a)
        again = Occupancy.assign(self.student, self.room_a)
        self.assertEqual(first.pk, again.pk)
        self.assertEqual(Occupancy.objects.filter(occupant=self.student).count(), 1)

    def test_release_is_a_noop_when_unassigned(self):
        self.assertIsNone(Occupancy.release(self.student))
