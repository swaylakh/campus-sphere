from django.db import models

from .approval import ApprovableMixin, ApprovalStatus

# Roles that may approve join requests, run the club and create its events.
CLUB_ADMIN_ROLES = ('leader', 'coordinator')


class Club(models.Model):
    """
    Club model representing student organizations and clubs
    """
    name = models.CharField(max_length=100, primary_key=True)
    type = models.CharField(max_length=50)  # e.g., Technical, Cultural, Sports
    description = models.TextField(blank=True)
    # through_fields is required because ClubMembership now has two FKs to User
    # (the applicant, and whoever decided the application).
    members = models.ManyToManyField(
        'User', through='ClubMembership', through_fields=('club', 'user'),
        related_name='clubs')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def approved_members(self):
        from .user import User
        return User.objects.filter(
            clubmembership__club=self, clubmembership__status=ApprovalStatus.APPROVED)

    def leadership(self):
        """Approved memberships that may run the club."""
        return self.clubmembership_set.filter(
            status=ApprovalStatus.APPROVED, role__in=CLUB_ADMIN_ROLES)

    def is_run_by(self, user):
        """Whether `user` may approve members and manage this club's events."""
        if not user or not user.is_authenticated:
            return False
        return self.leadership().filter(user=user).exists()


class ClubMembership(ApprovableMixin):
    """
    A student's application to join a club, and their role once approved.

    Students apply; the club's leader or coordinator approves, as may a campus
    admin. A pending row confers no membership.
    """
    ROLE_CHOICES = (
        ('member', 'Member'),
        ('leader', 'Leader'),
        ('coordinator', 'Coordinator'),
    )

    user = models.ForeignKey('User', on_delete=models.CASCADE)
    club = models.ForeignKey(Club, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')
    joined_date = models.DateField(auto_now_add=True)
    decided_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='membership_decisions')

    class Meta:
        unique_together = ('user', 'club')  # A user can apply to a club only once
        ordering = ['-joined_date']

    def __str__(self):
        return (f"{self.user.name} - {self.club.name} "
                f"({self.get_role_display()}, {self.get_status_display()})")