from django.db import models
from django.utils import timezone


class ApprovalStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class ApprovableMixin(models.Model):
    """
    Shared behaviour for records a student applies for and somebody approves.

    Used by Enrollment (approved by campus admins) and ClubMembership (approved
    by the club's leader, or by an admin).
    """
    status = models.CharField(
        max_length=10, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    @property
    def is_approved(self):
        return self.status == ApprovalStatus.APPROVED

    @property
    def is_pending(self):
        return self.status == ApprovalStatus.PENDING

    def decide(self, status, by=None):
        """Record an approval decision. `by` is stored when the model tracks it."""
        self.status = status
        self.decided_at = timezone.now()
        fields = ['status', 'decided_at']
        if by is not None and hasattr(self, 'decided_by'):
            self.decided_by = by
            fields.append('decided_by')
        self.save(update_fields=fields)
        return self

    def approve(self, by=None):
        return self.decide(ApprovalStatus.APPROVED, by)

    def reject(self, by=None):
        return self.decide(ApprovalStatus.REJECTED, by)
