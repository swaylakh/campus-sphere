"""Authentication, registration, profile and token revocation."""

from api.models import User

from .base import PASSWORD, APITestBase


class AuthTests(APITestBase):

    def test_obtain_and_refresh_token(self):
        response = self.client.post(
            '/api/auth/token/',
            {'id_no': self.student.id_no, 'password': PASSWORD},
            format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

        refreshed = self.client.post(
            '/api/auth/token/refresh/', {'refresh': response.data['refresh']}, format='json')
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn('access', refreshed.data)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            '/api/auth/token/',
            {'id_no': self.student.id_no, 'password': 'not-the-password'},
            format='json')
        self.assertEqual(response.status_code, 401)

    def test_register_creates_a_usable_account(self):
        response = self.client.post('/api/auth/register/', {
            'id_no': '2024A7PS9999G',
            'email': 'newbie@campus.edu',
            'name': 'New Student',
            'password': PASSWORD,
            'password_confirm': PASSWORD,
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)

        created = User.objects.get(id_no='2024A7PS9999G')
        self.assertTrue(created.check_password(PASSWORD))
        self.assertEqual(created.user_type, 'user')

        token = self.client.post(
            '/api/auth/token/',
            {'id_no': '2024A7PS9999G', 'password': PASSWORD}, format='json')
        self.assertEqual(token.status_code, 200)

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post('/api/auth/register/', {
            'id_no': '2024A7PS8888G',
            'email': 'mismatch@campus.edu',
            'name': 'Mismatch',
            'password': PASSWORD,
            'password_confirm': PASSWORD + 'x',
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('password_confirm', response.data)

    def test_anonymous_requests_are_rejected(self):
        self.assertEqual(self.client.get('/api/courses/').status_code, 401)

    def test_me_returns_the_requesting_user(self):
        self.login(self.student)
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id_no'], self.student.id_no)
        # branch is exposed on the detail serializer only
        self.assertIn('branch', response.data)

    def test_update_me_changes_name_and_password(self):
        self.login(self.student)
        response = self.client.patch('/api/users/update_me/', {
            'name': 'Renamed Student',
            'current_password': PASSWORD,
            'new_password': 'An0therStr0ng!Pass',
            'new_password_confirm': 'An0therStr0ng!Pass',
        }, format='json')
        self.assertEqual(response.status_code, 200, response.data)

        self.student.refresh_from_db()
        self.assertEqual(self.student.name, 'Renamed Student')
        self.assertTrue(self.student.check_password('An0therStr0ng!Pass'))

    def test_password_change_requires_the_current_password(self):
        self.login(self.student)
        response = self.client.patch('/api/users/update_me/', {
            'current_password': 'wrong',
            'new_password': 'An0therStr0ng!Pass',
            'new_password_confirm': 'An0therStr0ng!Pass',
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('current_password', response.data)


class LogoutTests(APITestBase):
    """Regression: BLACKLIST_AFTER_ROTATION was set but token_blacklist was not
    installed, so there was no way to revoke a refresh token at all."""

    def test_logout_blacklists_the_refresh_token(self):
        refresh = self.login(self.student)

        self.assertEqual(
            self.client.post('/api/auth/token/refresh/', {'refresh': refresh},
                             format='json').status_code, 200)

        self.assertEqual(
            self.client.post('/api/auth/logout/', {'refresh': refresh},
                             format='json').status_code, 204)

        self.assertEqual(
            self.client.post('/api/auth/token/refresh/', {'refresh': refresh},
                             format='json').status_code, 401)

    def test_logout_requires_a_refresh_token(self):
        self.login(self.student)
        self.assertEqual(
            self.client.post('/api/auth/logout/', {}, format='json').status_code, 400)
