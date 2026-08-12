"""Clubs, memberships and the shapes the Clubs / ClubDetail pages depend on."""

from api.models import Club, ClubMembership

from .base import APITestBase


class ClubReadTests(APITestBase):

    def test_list_and_retrieve_by_name(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/clubs/').status_code, 200)

        response = self.client.get(f'/api/clubs/{self.club.name}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], self.club.name)
        self.assertEqual(response.data['type'], 'Technical')

    def test_detail_exposes_memberships_with_nested_users(self):
        """ClubDetail reads `memberships[].user`; it used to read `members`."""
        self.login(self.student)
        response = self.client.get(f'/api/clubs/{self.club.name}/')

        self.assertIn('memberships', response.data)
        membership = response.data['memberships'][0]
        self.assertEqual(membership['user']['id_no'], self.student.id_no)
        self.assertEqual(membership['role'], 'leader')
        self.assertEqual(response.data['members_count'], 1)

    def test_club_with_a_dot_in_its_name_is_reachable(self):
        """DRF's default lookup regex [^/.]+ made these unreachable."""
        Club.objects.create(name='A.I. Society', type='Technical', description='x')
        self.login(self.student)
        response = self.client.get('/api/clubs/A.I. Society/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], 'A.I. Society')

    def test_my_clubs_returns_membership_objects_with_nested_club(self):
        """The Clubs page mapped `.name` over these, which was always undefined."""
        self.login(self.student)
        response = self.client.get('/api/club-memberships/my_clubs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([m['club']['name'] for m in response.data], [self.club.name])

    def test_my_clubs_is_empty_for_a_non_member(self):
        self.login(self.other_student)
        self.assertEqual(self.client.get('/api/club-memberships/my_clubs/').data, [])


class JoinLeaveTests(APITestBase):

    def test_join_then_leave(self):
        self.login(self.other_student)

        response = self.client.post(f'/api/clubs/{self.club.name}/join/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(ClubMembership.objects.filter(
            user=self.other_student, club=self.club).exists())

        response = self.client.post(f'/api/clubs/{self.club.name}/leave/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(ClubMembership.objects.filter(
            user=self.other_student, club=self.club).exists())

    def test_cannot_join_twice(self):
        self.login(self.other_student)
        self.client.post(f'/api/clubs/{self.club.name}/join/')
        self.assertEqual(
            self.client.post(f'/api/clubs/{self.club.name}/join/').status_code, 400)

    def test_sole_leader_cannot_leave(self):
        self.login(self.student)  # the only leader
        response = self.client.post(f'/api/clubs/{self.club.name}/leave/')
        self.assertEqual(response.status_code, 400)
        self.assertIn('transfer leadership', str(response.data))

    def test_leave_without_membership_is_a_400(self):
        self.login(self.other_student)
        self.assertEqual(
            self.client.post(f'/api/clubs/{self.club.name}/leave/').status_code, 400)


class AddMemberTests(APITestBase):
    """POST /clubs/{name}/members/ was a GET-only action, so the frontend's
    addMember call returned 405."""

    def test_leader_can_add_a_member_by_id(self):
        self.login(self.student)
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/',
            {'user_id': self.other_student.id_no}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(ClubMembership.objects.filter(
            user=self.other_student, club=self.club).exists())

    def test_member_can_be_added_by_email(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/',
            {'user_id': self.other_student.email}, format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_non_leader_cannot_add_members(self):
        self.login(self.other_student)
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/',
            {'user_id': self.other_student.id_no}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_unknown_user_is_a_404(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/', {'user_id': 'NOPE'}, format='json')
        self.assertEqual(response.status_code, 404)

    def test_adding_an_existing_member_is_a_400(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/',
            {'user_id': self.student.id_no}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_get_still_returns_the_member_list(self):
        self.login(self.student)
        response = self.client.get(f'/api/clubs/{self.club.name}/members/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['memberships']), 1)


class ClubWriteTests(APITestBase):

    def test_leader_can_edit_the_club(self):
        self.login(self.student)
        response = self.client.patch(
            f'/api/clubs/{self.club.name}/', {'description': 'Updated'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.club.refresh_from_db()
        self.assertEqual(self.club.description, 'Updated')

    def test_leader_cannot_delete_the_club(self):
        """Club leaders used to be able to delete their own club."""
        self.login(self.student)
        self.assertEqual(
            self.client.delete(f'/api/clubs/{self.club.name}/').status_code, 403)
        self.assertTrue(Club.objects.filter(pk=self.club.pk).exists())

    def test_a_developer_can_delete_the_club(self):
        self.login(self.developer)
        self.assertEqual(
            self.client.delete(f'/api/clubs/{self.club.name}/').status_code, 204)
        self.assertFalse(Club.objects.filter(pk=self.club.pk).exists())

    def test_non_member_cannot_edit_the_club(self):
        self.login(self.other_student)
        self.assertEqual(self.client.patch(
            f'/api/clubs/{self.club.name}/', {'description': 'Nope'}, format='json').status_code,
            403)
