from datetime import date

from django.core.exceptions import ValidationError
from django.db import models


class Hostel(models.Model):
    """
    Hostel model representing student accommodation
    """
    GENDER_CHOICES = (
        ('boys', "Boys' hostel"),
        ('girls', "Girls' hostel"),
    )
    # Which student gender a hostel houses. BITS Goa hostels are single-gender.
    GENDER_FOR_USER = {'male': 'boys', 'female': 'girls'}

    hostel_name = models.CharField(max_length=100)
    location = models.CharField(max_length=255, default='')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='boys')
    warden = models.CharField(max_length=100, default='')

    def accepts(self, user):
        """
        Whether `user` may be housed here.

        Users with no recorded gender are allowed through rather than locked
        out -- the field is optional, and refusing everyone without it would
        break accounts created before it existed.
        """
        required = self.GENDER_FOR_USER.get(getattr(user, 'gender', ''))
        return required is None or required == self.gender

    @property
    def total_rooms(self):
        """
        Number of rooms actually on record. This used to be a stored column set
        by hand at creation time and never reconciled with the Room rows, so it
        routinely disagreed with reality.
        """
        return self.rooms.count()

    def __str__(self):
        return self.hostel_name


class Room(models.Model):
    """
    Room within a hostel
    """
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=20)
    
    class Meta:
        unique_together = ('hostel', 'room_number')  # Room numbers must be unique within a hostel
    
    def __str__(self):
        return f"{self.hostel.hostel_name} - Room {self.room_number}"


class Occupancy(models.Model):
    """
    Represents the relationship between a user and their hostel room.

    A user may have many occupancy rows over time (one per room they have
    lived in), but only one may be active -- i.e. have a null to_date -- at
    any moment. That rule is enforced by the partial unique constraint below
    rather than by making `occupant` the primary key, which would have capped
    each user at a single room for all time and made reassignment impossible.
    """
    occupant = models.ForeignKey('User', on_delete=models.CASCADE,
                                 related_name='occupancies')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='occupants')
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)  # Null if currently occupied

    class Meta:
        verbose_name_plural = "Occupancies"
        ordering = ['-from_date']
        # NOTE: MariaDB does not support conditional unique constraints and
        # silently skips creating this one (Django raises models.W036). It is
        # declared anyway so deployments on MySQL 8 or PostgreSQL get real
        # database-level enforcement; save() below enforces the same rule in
        # Python so the invariant holds on every engine.
        constraints = [
            models.UniqueConstraint(
                fields=['occupant'],
                condition=models.Q(to_date__isnull=True),
                name='unique_active_occupancy',
            )
        ]

    def __str__(self):
        return f"{self.occupant.name} in {self.room}"

    def save(self, *args, **kwargs):
        if self.to_date is None:
            clash = Occupancy.objects.filter(
                occupant_id=self.occupant_id, to_date__isnull=True
            ).exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError(
                    'This user already has an active hostel room. End that '
                    'occupancy first, or use Occupancy.assign() to move them.'
                )
        super().save(*args, **kwargs)

    @classmethod
    def active_for(cls, user):
        """The user's current occupancy, or None."""
        return cls.objects.select_related('room__hostel').filter(
            occupant=user, to_date__isnull=True
        ).first()

    @classmethod
    def assign(cls, user, room, from_date=None):
        """
        Move `user` into `room`, closing any occupancy they currently hold.

        Returns the new Occupancy. Shared by the self-service assign action,
        admin bulk assignment and the occupancy serializer so all three agree
        on what reassignment means.
        """
        from_date = from_date or date.today()
        current = cls.active_for(user)
        if current:
            if current.room_id == room.id:
                return current
            current.to_date = from_date
            current.save(update_fields=['to_date'])
        return cls.objects.create(occupant=user, room=room, from_date=from_date)

    @classmethod
    def release(cls, user, to_date=None):
        """End the user's current occupancy. Returns it, or None if unassigned."""
        current = cls.active_for(user)
        if not current:
            return None
        current.to_date = to_date or date.today()
        current.save(update_fields=['to_date'])
        return current