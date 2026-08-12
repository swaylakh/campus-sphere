from django.db import models

from .approval import ApprovableMixin, ApprovalStatus


class Course(models.Model):
    """
    Course model representing academic courses in the university
    """
    COURSE_TYPE_CHOICES = (
        ('cdc', 'Compulsory Discipline Course'),
        ('elective', 'Discipline Elective'),
        ('other', 'Other'),
    )

    course_id = models.CharField(max_length=20, primary_key=True)
    course_name = models.CharField(max_length=255)
    department = models.CharField(max_length=100)  # Derived from course_id
    # Instructor-in-charge, as published in the semester's course allotment.
    instructor = models.CharField(max_length=200, blank=True)
    course_type = models.CharField(max_length=20, choices=COURSE_TYPE_CHOICES, default='other')
    # Some courses are offered under a second code for another programme,
    # e.g. CS F213 is also MAC F212.
    cross_listed_as = models.CharField(max_length=20, blank=True)
    # through_fields is required because Enrollment now has two FKs to User
    # (the applicant, and the admin who decided the application).
    students = models.ManyToManyField(
        'User', through='Enrollment', through_fields=('course', 'user'),
        related_name='courses')
    
    class Meta:
        ordering = ['course_id']
    
    @property
    def approved_students(self):
        """Only students whose application was approved are actually enrolled."""
        from .user import User
        return User.objects.filter(
            enrollment__course=self, enrollment__status=ApprovalStatus.APPROVED)

    def __str__(self):
        return f"{self.course_id}: {self.course_name}"

    def save(self, *args, **kwargs):
        """
        Override save to derive department from course_id
        Assuming course_id follows a format like CS101 where CS is the department code
        """
        # Extract department code from course_id (assuming it's the alphabetic prefix)
        import re
        dept_match = re.match(r'^([A-Za-z]+)', self.course_id)
        if dept_match:
            self.department = dept_match.group(1).upper()
        super().save(*args, **kwargs)


class Enrollment(ApprovableMixin):
    """
    A student's application to a course.

    Students apply; only campus admins (maintainer/developer) approve. A row in
    `pending` is a request, not an enrolment -- everything that counts students
    filters on status='approved'.
    """
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enrollment_date = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(
        'User', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='enrollment_decisions')

    class Meta:
        unique_together = ('user', 'course')  # A user can apply to a course only once
        ordering = ['-enrollment_date']

    def __str__(self):
        return f"{self.user.name} - {self.course.course_id} ({self.get_status_display()})"