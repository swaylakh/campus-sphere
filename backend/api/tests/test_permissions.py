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
    ('post', '/api/hostels/', {'hostel_name': 'New Bhawan', 'location': 'East', 'warden': 'Dr. X'}),
    ('post', '/api/clubs/', {'name': 'New Club', 'type': 'Cultural', 'description': 'x'}),
]


class AdminOnlyWriteTests(APITestBase):

    def test_regular_user_cannot_create_reference_data(self):
        self.login(self.student)
        for method, url, payload in ADMIN_WRITES:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, payload, format='json')
                self.assertEqual(response.status_code, 403, f'{url} -> {response.status_code}')

    def test_maintainer_can_create_reference_data(self):
        self.login(self.maintainer)
        for method, url, payload in ADMIN_WRITES:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, payload, format='json')
                self.assertEqual(response.status_code, 201, f'{url} -> {response.data}')

    def test_developer_can_create_reference_data(self):
        self.login(self.developer)
        response = self.client.post(
            '/api/courses/', {'course_id': 'PHY F101', 'course_name': 'Physics'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)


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
        self.login(self.maintainer)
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
