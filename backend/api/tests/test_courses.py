"""Courses, enrollment and bulk enrollment."""

from api.models import Course, Enrollment

from .base import APITestBase


class CourseReadTests(APITestBase):

    def test_list_and_retrieve(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/courses/').status_code, 200)

        response = self.client.get(f'/api/courses/{self.course.course_id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['course_name'], 'Data Structures')

    def test_department_is_derived_from_the_course_id(self):
        self.login(self.maintainer)
        response = self.client.post(
            '/api/courses/', {'course_id': 'BIO F101', 'course_name': 'Biology'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Course.objects.get(course_id='BIO F101').department, 'BIO')

    def test_students_action_lists_enrolled_users(self):
        self.enrol(self.other_student, self.course)
        self.login(self.student)

        response = self.client.get(f'/api/courses/{self.course.course_id}/students/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [s['id_no'] for s in response.data['students']], [self.other_student.id_no])

    def test_list_serializer_omits_the_expensive_branch_field(self):
        """branch queries Course per row; it cost one extra query per user on
        every list and nested use."""
        self.enrol(self.other_student, self.course)
        self.login(self.student)
        student = self.client.get(
            f'/api/courses/{self.course.course_id}/students/').data['students'][0]
        self.assertNotIn('branch', student)
        self.assertIn('year', student)


class EnrollmentTests(APITestBase):

    def test_enroll_then_unenroll(self):
        self.login(self.student)

        response = self.client.post(f'/api/courses/{self.course.course_id}/enroll/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(Enrollment.objects.filter(
            user=self.student, course=self.course).exists())

        response = self.client.post(f'/api/courses/{self.course.course_id}/unenroll/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Enrollment.objects.filter(
            user=self.student, course=self.course).exists())

    def test_cannot_enroll_twice(self):
        self.login(self.student)
        self.client.post(f'/api/courses/{self.course.course_id}/enroll/')
        self.assertEqual(
            self.client.post(f'/api/courses/{self.course.course_id}/enroll/').status_code, 400)

    def test_unenroll_without_enrolling_is_a_400(self):
        self.login(self.student)
        self.assertEqual(
            self.client.post(f'/api/courses/{self.course.course_id}/unenroll/').status_code, 400)

    def test_enrollments_list_is_scoped_to_the_requesting_user(self):
        """The Home dashboard relies on this to show only the user's courses."""
        self.enrol(self.student, self.course)
        self.enrol(self.other_student, self.other_course)

        self.login(self.student)
        response = self.client.get('/api/enrollments/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [e['course']['course_id'] for e in response.data], [self.course.course_id])

    def test_admin_sees_every_enrollment(self):
        self.enrol(self.student, self.course)
        self.enrol(self.other_student, self.other_course)

        self.login(self.maintainer)
        self.assertEqual(len(self.client.get('/api/enrollments/').data), 2)


class BulkEnrollmentTests(APITestBase):

    def test_requires_admin(self):
        self.login(self.student)
        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_enroll/',
            {'user_ids': [self.other_student.id_no]}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_admin_bulk_enrolls_and_bulk_unenrolls(self):
        self.login(self.maintainer)
        ids = [self.student.id_no, self.other_student.id_no]

        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_enroll/',
            {'user_ids': ids}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['success']), 2)
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 2)

        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_unenroll/',
            {'user_ids': ids}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 0)

    def test_unknown_users_are_reported(self):
        self.login(self.maintainer)
        response = self.client.post(
            f'/api/courses/{self.course.course_id}/bulk_enroll/',
            {'user_ids': ['NOPE001']}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['failed']), 1)


class RemovedFeatureTests(APITestBase):
    """Friends and Chat were removed; their routes must be gone."""

    def test_friend_and_chat_routes_are_gone(self):
        self.login(self.student)
        for url in ['/api/friends/', '/api/friend-requests/', '/api/chats/',
                    '/api/messages/', '/api/group-chats/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
