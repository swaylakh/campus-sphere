from django.db import models
from django.utils import timezone


class Event(models.Model):
    """
    Event model representing club events and activities.

    Note there is deliberately no future-date validation at the model layer.
    It used to live in `clean()`, called unconditionally from `save()`, which
    made every event permanently unsavable the moment it slipped into the past:
    editing a finished event -- or marking attendance on it -- raised an
    uncaught Django ValidationError and returned a 500. "Must be scheduled in
    the future" is a rule about creating an event, not an invariant of the row,
    so it is enforced in EventSerializer on create only.
    """
    name = models.CharField(max_length=200)
    club = models.ForeignKey('Club', on_delete=models.CASCADE, related_name='events')
    date_time = models.DateTimeField()
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Events are uniquely identified by the combination of club and date_time
        unique_together = ('club', 'date_time')
        ordering = ['date_time']

    def __str__(self):
        return f"{self.name} by {self.club.name} on {self.date_time.strftime('%Y-%m-%d %H:%M')}"

    @property
    def is_past(self):
        return self.date_time < timezone.now()


class EventParticipation(models.Model):
    """
    Represents users participating in events
    """
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='participations')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='participants')
    registered_at = models.DateTimeField(auto_now_add=True)
    attended = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('user', 'event')  # A user can register for an event only once
    
    def __str__(self):
        return f"{self.user.name} - {self.event.name}"