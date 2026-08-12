"""
The approval workflow.

Students apply; someone else decides. Course applications are decided by campus
admins only. Club join requests are decided by the club's leader or coordinator,
or by a campus admin. A pending row confers nothing.
"""

from api.models import ApprovalStatus, Club, ClubMembership, Enrollment

from .base import APITestBase


class CourseApplicationTests(APITestBase):

    def test_applying_creates_a_pending_request_not_an_enrolment(self):
        self.login(self.student)

        response = self.client.post(f'/api/courses/{self.course.course_id}/enroll/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['status'], ApprovalStatus.PENDING)

        enrollment = Enrollment.objects.get(user=self.student, course=self.course)
        self.assertFalse(enrollment.is_approved)

    def test_a_pending_applicant_is_not_counted_as_a_student(self):
        self.login(self.student)
        self.client.post(f'/api/courses/{self.course.course_id}/enroll/')

        response = self.client.get(f'/api/courses/{self.course.course_id}/students/')
        self.assertEqual(response.data['students'], [])

        detail = self.client.get(f'/api/courses/{self.course.course_id}/')
        self.assertEqual(detail.data['students_count'], 0)

    def test_students_cannot_approve_their_own_application(self):
        enrollment = self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.student)

        response = self.client.post(f'/api/enrollments/{enrollment.id}/approve/')
        self.assertEqual(response.status_code, 403)
        enrollment.refresh_from_db()
        self.assertFalse(enrollment.is_approved)

    def test_admin_approves_an_application(self):
        enrollment = self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.maintainer)

        response = self.client.post(f'/api/enrollments/{enrollment.id}/approve/')
        self.assertEqual(response.status_code, 200, response.data)

        enrollment.refresh_from_db()
        self.assertTrue(enrollment.is_approved)
        self.assertEqual(enrollment.decided_by, self.maintainer)
        self.assertIsNotNone(enrollment.decided_at)

        listing = self.client.get(f'/api/courses/{self.course.course_id}/students/')
        self.assertEqual([s['id_no'] for s in listing.data['students']], [self.student.id_no])

    def test_admin_rejects_an_application(self):
        enrollment = self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.developer)

        response = self.client.post(f'/api/enrollments/{enrollment.id}/reject/')
        self.assertEqual(response.status_code, 200, response.data)

        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, ApprovalStatus.REJECTED)

    def test_deciding_twice_is_a_400(self):
        enrollment = self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.maintainer)
        self.client.post(f'/api/enrollments/{enrollment.id}/approve/')
        self.assertEqual(
            self.client.post(f'/api/enrollments/{enrollment.id}/approve/').status_code, 400)

    def test_a_rejected_application_can_be_resubmitted(self):
        self.enrol(self.student, self.course, status=ApprovalStatus.REJECTED)
        self.login(self.student)

        response = self.client.post(f'/api/courses/{self.course.course_id}/enroll/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['status'], ApprovalStatus.PENDING)

    def test_pending_queue_is_admin_only(self):
        self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)

        self.login(self.student)
        self.assertEqual(self.client.get('/api/enrollments/pending/').status_code, 403)

        self.login(self.maintainer)
        response = self.client.get('/api/enrollments/pending/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_a_student_can_withdraw_a_pending_application(self):
        self.enrol(self.student, self.course, status=ApprovalStatus.PENDING)
        self.login(self.student)

        self.assertEqual(
            self.client.post(f'/api/courses/{self.course.course_id}/unenroll/').status_code, 204)
        self.assertFalse(
            Enrollment.objects.filter(user=self.student, course=self.course).exists())

    def test_bulk_enroll_approves_immediately(self):
        """An admin adding students directly is itself the approval."""
        self.login(self.maintainer)
        self.client.post(f'/api/courses/{self.course.course_id}/bulk_enroll/',
                         {'user_ids': [self.other_student.id_no]}, format='json')

        enrollment = Enrollment.objects.get(user=self.other_student, course=self.course)
        self.assertTrue(enrollment.is_approved)


class ClubApplicationTests(APITestBase):

    def test_applying_creates_a_pending_request(self):
        self.login(self.other_student)

        response = self.client.post(f'/api/clubs/{self.club.name}/join/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['status'], ApprovalStatus.PENDING)

    def test_a_pending_applicant_is_not_a_member(self):
        self.login(self.other_student)
        self.client.post(f'/api/clubs/{self.club.name}/join/')

        response = self.client.get(f'/api/clubs/{self.club.name}/')
        member_ids = [m['user']['id_no'] for m in response.data['memberships']]
        self.assertNotIn(self.other_student.id_no, member_ids)
        self.assertEqual(response.data['members_count'], 1)

    def test_the_club_leader_sees_and_approves_requests(self):
        membership = self.add_member(
            self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.student)  # leader of Coding Club

        queue = self.client.get(f'/api/clubs/{self.club.name}/requests/')
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(len(queue.data), 1)

        response = self.client.post(f'/api/club-memberships/{membership.id}/approve/')
        self.assertEqual(response.status_code, 200, response.data)

        membership.refresh_from_db()
        self.assertTrue(membership.is_approved)
        self.assertEqual(membership.decided_by, self.student)

    def test_an_unrelated_student_cannot_approve(self):
        membership = self.add_member(
            self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.female_student)

        # 404 rather than 403: the membership is outside this user's queryset
        # entirely, so the API does not confirm it exists.
        response = self.client.post(f'/api/club-memberships/{membership.id}/approve/')
        self.assertIn(response.status_code, (403, 404))
        membership.refresh_from_db()
        self.assertFalse(membership.is_approved)

    def test_an_applicant_cannot_approve_themselves(self):
        membership = self.add_member(
            self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.other_student)

        self.assertEqual(
            self.client.post(f'/api/club-memberships/{membership.id}/approve/').status_code, 403)

    def test_a_campus_admin_can_approve_for_any_club(self):
        membership = self.add_member(
            self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.maintainer)

        response = self.client.post(f'/api/club-memberships/{membership.id}/approve/')
        self.assertEqual(response.status_code, 200, response.data)

    def test_the_request_queue_is_leader_only(self):
        self.login(self.other_student)
        self.assertEqual(
            self.client.get(f'/api/clubs/{self.club.name}/requests/').status_code, 403)

    def test_pending_across_clubs_is_scoped_to_what_you_lead(self):
        other_club = Club.objects.create(name='MuSoc', type='Cultural')
        self.add_member(self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.add_member(self.female_student, other_club, status=ApprovalStatus.PENDING)

        # The student leads Coding Club only.
        self.login(self.student)
        response = self.client.get('/api/club-memberships/pending/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([m['club']['name'] for m in response.data], [self.club.name])

        # An admin sees both.
        self.login(self.maintainer)
        self.assertEqual(len(self.client.get('/api/club-memberships/pending/').data), 2)

    def test_a_leader_adding_a_member_approves_them_outright(self):
        self.login(self.student)
        self.client.post(f'/api/clubs/{self.club.name}/members/',
                         {'user_id': self.other_student.id_no}, format='json')

        membership = ClubMembership.objects.get(user=self.other_student, club=self.club)
        self.assertTrue(membership.is_approved)

    def test_my_clubs_reports_the_application_status(self):
        self.add_member(self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.other_student)

        response = self.client.get('/api/club-memberships/my_clubs/')
        self.assertEqual(response.data[0]['status'], ApprovalStatus.PENDING)


class LeadershipTransferTests(APITestBase):

    def setUp(self):
        self.successor = self.add_member(self.other_student, self.club)

    def test_leader_transfers_and_becomes_a_member(self):
        self.login(self.student)

        response = self.client.post(
            f'/api/clubs/{self.club.name}/transfer_leadership/',
            {'user_id': self.other_student.id_no}, format='json')
        self.assertEqual(response.status_code, 200, response.data)

        self.successor.refresh_from_db()
        self.assertEqual(self.successor.role, 'leader')

        outgoing = ClubMembership.objects.get(user=self.student, club=self.club)
        self.assertEqual(outgoing.role, 'member')
        self.assertTrue(outgoing.is_approved)

    def test_the_new_leader_can_then_approve_requests(self):
        self.login(self.student)
        self.client.post(f'/api/clubs/{self.club.name}/transfer_leadership/',
                         {'user_id': self.other_student.id_no}, format='json')

        pending = self.add_member(
            self.female_student, self.club, status=ApprovalStatus.PENDING)

        self.login(self.other_student)
        self.assertEqual(
            self.client.post(f'/api/club-memberships/{pending.id}/approve/').status_code, 200)

    def test_the_former_leader_can_no_longer_approve(self):
        self.login(self.student)
        self.client.post(f'/api/clubs/{self.club.name}/transfer_leadership/',
                         {'user_id': self.other_student.id_no}, format='json')

        pending = self.add_member(
            self.female_student, self.club, status=ApprovalStatus.PENDING)
        response = self.client.post(f'/api/club-memberships/{pending.id}/approve/')
        self.assertIn(response.status_code, (403, 404))
        pending.refresh_from_db()
        self.assertFalse(pending.is_approved)

    def test_a_plain_member_cannot_transfer_leadership(self):
        self.login(self.other_student)
        self.assertEqual(self.client.post(
            f'/api/clubs/{self.club.name}/transfer_leadership/',
            {'user_id': self.other_student.id_no}, format='json').status_code, 403)

    def test_cannot_transfer_to_a_pending_applicant(self):
        applicant = self.add_member(
            self.female_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.student)

        response = self.client.post(
            f'/api/clubs/{self.club.name}/transfer_leadership/',
            {'user_id': self.female_student.id_no}, format='json')
        self.assertEqual(response.status_code, 404)
        applicant.refresh_from_db()
        self.assertEqual(applicant.role, 'member')

    def test_leads_clubs_is_reported_on_the_profile(self):
        """The UI uses this to decide who sees the Approvals section."""
        self.login(self.student)
        self.assertEqual(self.client.get('/api/users/me/').data['leads_clubs'],
                         [self.club.name])

        self.login(self.other_student)
        self.assertEqual(self.client.get('/api/users/me/').data['leads_clubs'], [])


class ClubEventPermissionTests(APITestBase):
    """Event management follows club leadership."""

    def _payload(self):
        from datetime import timedelta
        from django.utils import timezone
        return {
            'name': 'New Event',
            'club': self.club.name,
            'date_time': (timezone.now() + timedelta(days=7)).isoformat(),
            'location': 'D-Block',
        }

    def test_a_leader_can_create_an_event(self):
        self.login(self.student)
        response = self.client.post('/api/events/', self._payload(), format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_a_plain_member_cannot_create_an_event(self):
        self.add_member(self.other_student, self.club)
        self.login(self.other_student)
        response = self.client.post('/api/events/', self._payload(), format='json')
        self.assertEqual(response.status_code, 403)

    def test_a_pending_applicant_cannot_create_an_event(self):
        self.add_member(self.other_student, self.club, status=ApprovalStatus.PENDING)
        self.login(self.other_student)
        self.assertEqual(
            self.client.post('/api/events/', self._payload(), format='json').status_code, 403)

    def test_a_plain_member_cannot_edit_the_clubs_event(self):
        self.add_member(self.other_student, self.club)
        self.login(self.other_student)
        response = self.client.patch(
            f'/api/events/{self.future_event.id}/', {'location': 'Moved'}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_leadership_transfer_moves_event_rights(self):
        self.add_member(self.other_student, self.club)
        self.login(self.student)
        self.client.post(f'/api/clubs/{self.club.name}/transfer_leadership/',
                         {'user_id': self.other_student.id_no}, format='json')

        # The new leader can create events...
        self.login(self.other_student)
        self.assertEqual(
            self.client.post('/api/events/', self._payload(), format='json').status_code, 201)

        # ...and the former leader can no longer.
        self.login(self.student)
        payload = dict(self._payload(), name='Another Event')
        self.assertEqual(
            self.client.post('/api/events/', payload, format='json').status_code, 403)


class StaffAreNotStudentsTests(APITestBase):
    """
    Developers and maintainers administer the campus. They are never enrolled in
    a course, admitted to a club, or given a hostel room.
    """

    def test_staff_cannot_apply_for_a_course(self):
        for staff in (self.maintainer, self.developer):
            with self.subTest(user=staff.id_no):
                self.login(staff)
                response = self.client.post(f'/api/courses/{self.course.course_id}/enroll/')
                self.assertEqual(response.status_code, 403)
                self.assertFalse(
                    Enrollment.objects.filter(user=staff, course=self.course).exists())

    def test_staff_cannot_apply_to_a_club(self):
        for staff in (self.maintainer, self.developer):
            with self.subTest(user=staff.id_no):
                self.login(staff)
                response = self.client.post(f'/api/clubs/{self.club.name}/join/')
                self.assertEqual(response.status_code, 403)
                self.assertFalse(
                    ClubMembership.objects.filter(user=staff, club=self.club).exists())

    def test_staff_cannot_be_given_a_hostel_room(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/hostels/{self.hostel.id}/assign/',
            {'room_id': self.room_a.id}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_an_admin_cannot_bulk_enrol_a_staff_account(self):
        self.login(self.developer)
        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_enroll/',
            {'user_ids': [self.maintainer.id_no, self.student.id_no]}, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([s['user_id'] for s in response.data['success']],
                         [self.student.id_no])
        self.assertEqual([f['user_id'] for f in response.data['failed']],
                         [self.maintainer.id_no])

    def test_an_admin_cannot_bulk_assign_a_staff_account_a_room(self):
        self.login(self.developer)
        response = self.client.post(f'/api/hostels/{self.hostel.id}/bulk_assign/', {
            'user_ids': [self.maintainer.id_no, self.student.id_no],
            'room_id': self.room_a.id,
        }, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([f['user_id'] for f in response.data['failed']],
                         [self.maintainer.id_no])

    def test_a_leader_cannot_add_a_staff_account_to_their_club(self):
        self.login(self.student)  # leader of Coding Club
        response = self.client.post(
            f'/api/clubs/{self.club.name}/members/',
            {'user_id': self.maintainer.id_no}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            ClubMembership.objects.filter(user=self.maintainer, club=self.club).exists())

    def test_my_courses_is_scoped_even_for_an_admin(self):
        """
        Regression: the Courses page read /enrollments/, which is deliberately
        unscoped for admins so they can work the approval queue. Mapping those
        rows by course_id made every admin look enrolled in every course any
        student had joined.
        """
        self.enrol(self.student, self.course)
        self.enrol(self.other_student, self.other_course)

        self.login(self.maintainer)
        # The plain list still shows everything -- the approval queue needs it.
        self.assertEqual(len(self.client.get('/api/enrollments/').data), 2)
        # ...but "mine" is empty, because staff take no courses.
        self.assertEqual(self.client.get('/api/enrollments/my_courses/').data, [])

    def test_my_courses_returns_only_the_requesting_students_rows(self):
        self.enrol(self.student, self.course)
        self.enrol(self.other_student, self.other_course)

        self.login(self.student)
        response = self.client.get('/api/enrollments/my_courses/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([e['course']['course_id'] for e in response.data],
                         [self.course.course_id])
