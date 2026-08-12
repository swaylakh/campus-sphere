"""
Events, registration and attendance.

Headline regression: Event.save() called clean() unconditionally, so any event
that had slipped into the past raised an uncaught Django ValidationError and
returned a 500 on edit -- attendance could never be marked. Detail routes also
inherited the future-only list filter, turning every past event into a 404.
"""

from datetime import timedelta

from django.utils import timezone

from api.models import Event, EventParticipation

from .base import APITestBase


class EventListTests(APITestBase):

    def test_list_shows_only_future_events_by_default(self):
        self.login(self.student)
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([e['id'] for e in response.data], [self.future_event.id])

    def test_include_past_returns_finished_events_too(self):
        self.login(self.student)
        response = self.client.get('/api/events/?include_past=true')
        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            [e['id'] for e in response.data], [self.future_event.id, self.past_event.id])

    def test_filter_by_club_name(self):
        self.login(self.student)
        self.assertEqual(len(self.client.get(f'/api/events/?club={self.club.name}').data), 1)
        self.assertEqual(len(self.client.get('/api/events/?club=Nonexistent').data), 0)

    def test_serializer_exposes_club_name_and_is_past(self):
        self.login(self.student)
        event = self.client.get('/api/events/').data[0]
        self.assertEqual(event['club_name'], self.club.name)
        self.assertFalse(event['is_past'])


class PastEventTests(APITestBase):

    def test_past_event_detail_is_reachable(self):
        """The default future-only queryset used to 404 these."""
        self.login(self.student)
        response = self.client.get(f'/api/events/{self.past_event.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['is_past'])

    def test_editing_a_past_event_succeeds(self):
        """This returned HTTP 500 before -- an uncaught Django ValidationError."""
        self.login(self.developer)
        response = self.client.patch(
            f'/api/events/{self.past_event.id}/', {'location': 'Relocated Hall'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)

        self.past_event.refresh_from_db()
        self.assertEqual(self.past_event.location, 'Relocated Hall')

    def test_creating_an_event_in_the_past_is_rejected_with_400(self):
        self.login(self.developer)
        response = self.client.post('/api/events/', {
            'name': 'Backdated',
            'club': self.club.name,
            'date_time': (timezone.now() - timedelta(days=1)).isoformat(),
            'location': 'Nowhere',
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('date_time', response.data)

    def test_cannot_register_for_a_past_event(self):
        self.login(self.other_student)
        response = self.client.post(f'/api/events/{self.past_event.id}/register/')
        self.assertEqual(response.status_code, 400)


class EventWriteTests(APITestBase):

    def test_club_member_can_create_an_event(self):
        self.login(self.student)  # leader of Coding Club
        response = self.client.post('/api/events/', {
            'name': 'Member Event',
            'club': self.club.name,
            'date_time': (timezone.now() + timedelta(days=5)).isoformat(),
            'location': 'Room 1',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)

    def test_non_member_cannot_create_an_event_for_that_club(self):
        self.login(self.other_student)
        response = self.client.post('/api/events/', {
            'name': 'Outsider Event',
            'club': self.club.name,
            'date_time': (timezone.now() + timedelta(days=5)).isoformat(),
            'location': 'Room 1',
        }, format='json')
        self.assertEqual(response.status_code, 403)

    def test_a_developer_can_delete_an_event(self):
        self.login(self.developer)
        response = self.client.delete(f'/api/events/{self.future_event.id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Event.objects.filter(pk=self.future_event.pk).exists())


class RegistrationTests(APITestBase):

    def test_register_then_unregister(self):
        self.login(self.other_student)

        response = self.client.post(f'/api/events/{self.future_event.id}/register/')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(EventParticipation.objects.filter(
            user=self.other_student, event=self.future_event).exists())

        response = self.client.post(f'/api/events/{self.future_event.id}/unregister/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(EventParticipation.objects.filter(
            user=self.other_student, event=self.future_event).exists())

    def test_cannot_register_twice(self):
        self.login(self.other_student)
        self.client.post(f'/api/events/{self.future_event.id}/register/')
        self.assertEqual(
            self.client.post(f'/api/events/{self.future_event.id}/register/').status_code, 400)

    def test_unregister_without_registering_is_a_400(self):
        self.login(self.other_student)
        self.assertEqual(
            self.client.post(f'/api/events/{self.future_event.id}/unregister/').status_code, 400)

    def test_participants_action_lists_registrations(self):
        self.register_for(self.other_student, self.future_event)
        self.login(self.student)

        response = self.client.get(f'/api/events/{self.future_event.id}/participants/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [p['user']['id_no'] for p in response.data['participants']],
            [self.other_student.id_no])

    def test_my_events_returns_only_the_requesting_users_registrations(self):
        self.register_for(self.student, self.future_event)
        self.register_for(self.other_student, self.past_event)

        self.login(self.student)
        response = self.client.get('/api/event-participations/my_events/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p['event']['id'] for p in response.data], [self.future_event.id])


class AttendanceTests(APITestBase):
    """Marking attendance is only meaningful for events that have happened, so
    it depends on the past-event fix above."""

    def test_a_developer_can_mark_attendance_on_a_past_event(self):
        participation = self.register_for(self.other_student, self.past_event)
        self.login(self.developer)

        response = self.client.patch(
            f'/api/event-participations/{participation.id}/', {'attended': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)

        participation.refresh_from_db()
        self.assertTrue(participation.attended)

    def test_unrelated_student_cannot_mark_attendance(self):
        participation = self.register_for(self.other_student, self.past_event)
        self.login(self.other_student)  # not a member of the organising club

        response = self.client.patch(
            f'/api/event-participations/{participation.id}/', {'attended': True}, format='json')
        self.assertEqual(response.status_code, 403)
