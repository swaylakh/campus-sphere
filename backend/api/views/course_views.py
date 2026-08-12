from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from ..models import Course, Enrollment, User, ApprovalStatus
from ..serializers.course_serializers import (
    CourseSerializer, CourseDetailSerializer, EnrollmentSerializer, CourseWithStudentsSerializer
)


def is_campus_admin(user):
    return getattr(user, 'user_type', None) in ('developer', 'maintainer')


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to create/edit courses
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated request
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Write permissions are only allowed to admins
        return request.user.user_type in ['developer', 'maintainer']


class CourseViewSet(viewsets.ModelViewSet):
    """
    API endpoint for courses
    """
    queryset = Course.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    # Enrolling yourself is a POST, so the class-level IsAdminOrReadOnly used to
    # reject it with 403 for every regular student -- the exact users the feature
    # exists for. bulk_enroll/bulk_unenroll appear here too because they run
    # their own inline admin check, which is then the authoritative one.
    SELF_SERVICE_ACTIONS = ('enroll', 'unenroll', 'bulk_enroll', 'bulk_unenroll')

    def get_permissions(self):
        if self.action in self.SELF_SERVICE_ACTIONS:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CourseDetailSerializer
        elif self.action == 'students':
            return CourseWithStudentsSerializer
        return CourseSerializer
    
    @action(detail=True, methods=['get'])
    def students(self, request, pk=None):
        """
        Returns the students enrolled in a course
        """
        course = self.get_object()
        serializer = CourseWithStudentsSerializer(course)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def enroll(self, request, pk=None):
        """
        Applies the current user to a course.

        This creates a PENDING request, not an enrolment -- only a maintainer or
        developer can approve it. A previously rejected application may be
        resubmitted.
        """
        if request.user.is_campus_staff:
            return Response(
                {"detail": "Staff accounts are administrative and cannot enrol in courses."},
                status=status.HTTP_403_FORBIDDEN)

        course = self.get_object()

        existing = Enrollment.objects.filter(user=request.user, course=course).first()
        if existing:
            if existing.status == ApprovalStatus.REJECTED:
                existing.status = ApprovalStatus.PENDING
                existing.decided_at = None
                existing.decided_by = None
                existing.save(update_fields=['status', 'decided_at', 'decided_by'])
                return Response(EnrollmentSerializer(existing).data,
                                status=status.HTTP_201_CREATED)
            message = ("You are already enrolled in this course."
                       if existing.is_approved
                       else "You have already applied for this course.")
            return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)

        enrollment = Enrollment.objects.create(user=request.user, course=course)
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def unenroll(self, request, pk=None):
        """
        Withdraws the current user's application, or drops the course if it was
        already approved.
        """
        course = self.get_object()

        try:
            enrollment = Enrollment.objects.get(user=request.user, course=course)
        except Enrollment.DoesNotExist:
            return Response(
                {"detail": "You have not applied for this course."},
                status=status.HTTP_400_BAD_REQUEST
            )

        enrollment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'], url_path='requests')
    def requests(self, request, pk=None):
        """Pending applications for this course (admin only)."""
        if not is_campus_admin(request.user):
            return Response({"detail": "You do not have permission to perform this action."},
                            status=status.HTTP_403_FORBIDDEN)
        course = self.get_object()
        pending = Enrollment.objects.select_related('user').filter(
            course=course, status=ApprovalStatus.PENDING)
        return Response(EnrollmentSerializer(pending, many=True).data)


    @action(detail=True, methods=['post'])
    def bulk_enroll(self, request, pk=None):
        """
        Bulk enroll students in a course (admin only)
        """
        if request.user.user_type not in ['developer', 'maintainer']:
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN
            )
            
        course = self.get_object()
        user_ids = request.data.get('user_ids', [])
        
        if not user_ids:
            return Response(
                {"detail": "No user IDs provided."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        results = {'success': [], 'failed': []}
        
        for user_id in user_ids:
            try:
                # Check if user exists
                user = User.objects.get(id_no=user_id)
                
                if user.is_campus_staff:
                    results['failed'].append({
                        'user_id': user_id,
                        'reason': 'Staff accounts cannot be enrolled in courses',
                    })
                    continue

                # Admin bulk enrolment is itself the approval, so these go
                # straight to approved rather than sitting in the queue.
                enrollment, created = Enrollment.objects.get_or_create(
                    user=user, course=course,
                    defaults={'status': ApprovalStatus.APPROVED,
                              'decided_at': timezone.now(),
                              'decided_by': request.user})
                if created or not enrollment.is_approved:
                    if not created:
                        enrollment.approve(by=request.user)
                    results['success'].append({
                        'user_id': user_id,
                        'name': user.name
                    })
                else:
                    results['failed'].append({
                        'user_id': user_id,
                        'reason': 'Already enrolled'
                    })
            except User.DoesNotExist:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': 'User not found'
                })
            except Exception as e:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': str(e)
                })
        
        return Response(results)
    
    @action(detail=True, methods=['post'])
    def bulk_unenroll(self, request, pk=None):
        """
        Bulk unenroll students from a course (admin only)
        """
        if request.user.user_type not in ['developer', 'maintainer']:
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN
            )
            
        course = self.get_object()
        user_ids = request.data.get('user_ids', [])
        
        if not user_ids:
            return Response(
                {"detail": "No user IDs provided."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        results = {'success': [], 'failed': []}
        
        for user_id in user_ids:
            try:
                # Check if user exists
                user = User.objects.get(id_no=user_id)
                
                # Check if enrollment exists
                try:
                    enrollment = Enrollment.objects.get(user=user, course=course)
                    enrollment.delete()
                    results['success'].append({
                        'user_id': user_id,
                        'name': user.name
                    })
                except Enrollment.DoesNotExist:
                    results['failed'].append({
                        'user_id': user_id,
                        'reason': 'Not enrolled in this course'
                    })
            except User.DoesNotExist:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': 'User not found'
                })
            except Exception as e:
                results['failed'].append({
                    'user_id': user_id,
                    'reason': str(e)
                })
        
        return Response(results)


class EnrollmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for course enrollments
    """
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        This view should return a list of all enrollments for the currently authenticated user
        or all enrollments for admins. `?status=` narrows by approval state.
        """
        user = self.request.user
        queryset = Enrollment.objects.select_related('user', 'course')
        if not is_campus_admin(user):
            queryset = queryset.filter(user=user)

        requested_status = self.request.query_params.get('status')
        if requested_status:
            queryset = queryset.filter(status=requested_status)
        return queryset

    @action(detail=False, methods=['get'])
    def my_courses(self, request):
        """
        The requesting user's own applications and enrolments.

        The plain list is deliberately unscoped for admins so they can work the
        approval queue -- which meant the Courses page, reading that list, showed
        an admin as enrolled in every course any student had joined. Callers that
        want "mine" must say so explicitly, as with my_clubs and my_events.
        """
        queryset = Enrollment.objects.select_related('course').filter(user=request.user)
        return Response(self.get_serializer(queryset, many=True).data)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Every course application awaiting a decision (admin only)."""
        if not is_campus_admin(request.user):
            return Response({"detail": "You do not have permission to perform this action."},
                            status=status.HTTP_403_FORBIDDEN)
        queryset = Enrollment.objects.select_related('user', 'course').filter(
            status=ApprovalStatus.PENDING)
        return Response(self.get_serializer(queryset, many=True).data)

    def _decide(self, request, decision):
        """Shared approve/reject handler. Course approval is admin-only."""
        if not is_campus_admin(request.user):
            return Response({"detail": "Only a maintainer or developer can decide course applications."},
                            status=status.HTTP_403_FORBIDDEN)
        enrollment = self.get_object()
        if enrollment.status == decision:
            return Response({"detail": f"This application is already {decision}."},
                            status=status.HTTP_400_BAD_REQUEST)
        enrollment.decide(decision, by=request.user)
        return Response(self.get_serializer(enrollment).data)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._decide(request, ApprovalStatus.APPROVED)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._decide(request, ApprovalStatus.REJECTED)


    def create(self, request, *args, **kwargs):
        """
        Create enrollment(s) - allows admin to enroll others
        """
        # Check if admin is trying to enroll other users
        if request.user.user_type in ['developer', 'maintainer']:
            # Handle bulk enrollment
            if 'bulk_enrollments' in request.data:
                created_enrollments = []
                errors = []
                
                for enrollment_data in request.data['bulk_enrollments']:
                    serializer = self.get_serializer(data=enrollment_data)
                    if serializer.is_valid():
                        try:
                            enrollment = serializer.save()
                            created_enrollments.append(self.get_serializer(enrollment).data)
                        except Exception as e:
                            errors.append(f"{enrollment_data}: {str(e)}")
                    else:
                        errors.append(f"{enrollment_data}: {serializer.errors}")
                
                return Response({
                    'created': created_enrollments,
                    'errors': errors
                }, status=status.HTTP_207_MULTI_STATUS if errors else status.HTTP_201_CREATED)
            
            # Regular single enrollment
            return super().create(request, *args, **kwargs)
        else:
            # Non-admin users can only enroll themselves
            data = request.data.copy()
            data['user_id'] = request.user.id_no
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)