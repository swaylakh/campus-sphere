"""
The three-tier permission model the README promises: developer and maintainer
are administrative, regular users can only act on themselves.

Nothing verified this before, and two real holes existed: any authenticated user
could enumerate and read every profile, and POST /api/users/ was reachable by
anyone.
"""

from api.models import User

from .base import PASSWORD, APITestBase

ADMIN_WRITES = [
    ('post', '/api/courses/', {'course_id': 'BIO F101', 'course_name': 'Biology'}),
    ('post', '/api/hostels/', {'hostel_name': 'New Bhawan', 'location': 'East'}),
    ('post', '/api/clubs/', {'name': 'New Club', 'type': 'Cultural', 'description': 'x'}),
]


class CatalogueIsDeveloperOnlyTests(APITestBase):
    """
    The catalogue -- courses, hostels, clubs -- belongs to developers. A
    maintainer operates it (approvals, enrolment, room allocation) but never
    adds to it.
    """

    def test_regular_user_cannot_create_reference_data(self):
        self.login(self.student)
        for method, url, payload in ADMIN_WRITES:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, payload, format='json')
                self.assertEqual(response.status_code, 403, f'{url} -> {response.status_code}')

    def test_maintainer_cannot_create_reference_data(self):
        self.login(self.maintainer)
        for method, url, payload in ADMIN_WRITES:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, payload, format='json')
                self.assertEqual(response.status_code, 403, f'{url} -> {response.status_code}')

    def test_developer_can_create_reference_data(self):
        self.login(self.developer)
        for method, url, payload in ADMIN_WRITES:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, payload, format='json')
                self.assertEqual(response.status_code, 201, f'{url} -> {response.data}')

    def test_maintainer_cannot_edit_or_delete_the_catalogue(self):
        self.login(self.maintainer)
        self.assertEqual(self.client.patch(
            f'/api/courses/{self.course.course_id}/',
            {'course_name': 'Renamed'}, format='json').status_code, 403)
        self.assertEqual(
            self.client.delete(f'/api/hostels/{self.hostel.id}/').status_code, 403)

    def test_maintainer_cannot_add_rooms(self):
        self.login(self.maintainer)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.hostel.id}/create_rooms/',
            {'room_count': 2, 'starting_number': 400}, format='json').status_code, 403)

    def test_maintainer_cannot_create_or_delete_accounts(self):
        self.login(self.maintainer)
        self.assertEqual(self.client.post('/api/users/', {
            'id_no': '2025A7PS7777G', 'email': 'x@campus.edu', 'name': 'X',
            'password': PASSWORD, 'password_confirm': PASSWORD}, format='json').status_code, 403)
        self.assertEqual(
            self.client.delete(f'/api/users/{self.student.id_no}/').status_code, 403)


class MaintainerCanOperateTests(APITestBase):
    """What a maintainer *can* do: approve, enrol and allocate."""

    def test_maintainer_approves_a_course_application(self):
        from api.models import ApprovalStatus
        enrollment = self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.maintainer)
        self.assertEqual(
            self.client.post(f'/api/enrollments/{enrollment.id}/approve/').status_code, 200)

    def test_maintainer_approves_a_club_join_request(self):
        from api.models import ApprovalStatus
        membership = self.add_member(
            self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.maintainer)
        self.assertEqual(self.client.post(
            f'/api/club-memberships/{membership.id}/approve/').status_code, 200)

    def test_maintainer_allocates_a_hostel_room(self):
        self.login(self.maintainer)
        self.assertEqual(self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/',
            {'user_id': self.student.id_no, 'room_id': self.room_a.id},
            format='json').status_code, 201)

    def test_maintainer_bulk_enrols_students(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_enroll/',
            {'user_ids': [self.student.id_no]}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['success']), 1)

    def test_maintainer_can_still_list_users(self):
        """Needed for the bulk-enrolment and room-allocation pickers."""
        self.login(self.maintainer)
        self.assertEqual(self.client.get('/api/users/').status_code, 200)


class UserEndpointPermissionTests(APITestBase):
    """Regression: IsUserOrAdmin returned True for every SAFE method."""

    def test_regular_user_cannot_list_all_users(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/users/').status_code, 403)

    def test_admin_can_list_all_users(self):
        self.login(self.maintainer)
        self.assertEqual(self.client.get('/api/users/').status_code, 200)

    def test_regular_user_cannot_read_another_profile(self):
        self.login(self.student)
        self.assertEqual(
            self.client.get(f'/api/users/{self.other_student.id_no}/').status_code, 403)

    def test_regular_user_can_read_own_profile(self):
        self.login(self.student)
        response = self.client.get(f'/api/users/{self.student.id_no}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id_no'], self.student.id_no)

    def test_regular_user_cannot_edit_another_profile(self):
        self.login(self.student)
        response = self.client.patch(
            f'/api/users/{self.other_student.id_no}/', {'name': 'Hacked'}, format='json')
        self.assertEqual(response.status_code, 403)
        self.other_student.refresh_from_db()
        self.assertNotEqual(self.other_student.name, 'Hacked')


class AdminUserCreationTests(APITestBase):
    """Regression: POST /api/users/ fell through to UserSerializer, where id_no
    and user_type are read-only and there is no password field, producing rows
    with a blank primary key and an unusable password."""

    PAYLOAD = {
        'id_no': '2025A7PS4444G',
        'email': 'created@campus.edu',
        'name': 'Created User',
        'password': PASSWORD,
        'password_confirm': PASSWORD,
    }

    def test_regular_user_cannot_create_users(self):
        self.login(self.student)
        self.assertEqual(
            self.client.post('/api/users/', self.PAYLOAD, format='json').status_code, 403)

    def test_admin_created_user_has_a_working_password_and_id(self):
        self.login(self.developer)
        response = self.client.post('/api/users/', self.PAYLOAD, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['id_no'], '2025A7PS4444G')

        created = User.objects.get(id_no='2025A7PS4444G')
        self.assertTrue(created.check_password(PASSWORD))
        self.assertEqual(created.user_type, 'user')

        self.logout()
        self.assertEqual(self.client.post(
            '/api/auth/token/',
            {'id_no': '2025A7PS4444G', 'password': PASSWORD}, format='json').status_code, 200)

    def test_admin_can_create_a_maintainer(self):
        self.login(self.developer)
        payload = dict(self.PAYLOAD, id_no='2025A7PS5555G',
                       email='newmaint@campus.edu', user_type='maintainer')
        response = self.client.post('/api/users/', payload, format='json')
        self.assertEqual(response.status_code, 201, response.data)

        created = User.objects.get(id_no='2025A7PS5555G')
        self.assertEqual(created.user_type, 'maintainer')
        self.assertTrue(created.is_staff)
