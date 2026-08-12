from rest_framework import serializers
from ..models import Course, Enrollment
from .user_serializers import UserSerializer


class CourseSerializer(serializers.ModelSerializer):
    """
    Basic Course serializer
    """
    class Meta:
        model = Course
        fields = ['course_id', 'course_name', 'department', 'instructor',
                  'course_type', 'cross_listed_as']
        read_only_fields = ['department']  # Department is derived from course_id


class CourseDetailSerializer(serializers.ModelSerializer):
    """
    Detailed Course serializer with student information
    """
    students_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = ['course_id', 'course_name', 'department', 'instructor',
                  'course_type', 'cross_listed_as', 'students_count']
        read_only_fields = ['department']
    
    def get_students_count(self, obj):
        # Pending applications are not enrolments.
        return obj.approved_students.count()


class EnrollmentSerializer(serializers.ModelSerializer):
    """
    Serializer for course enrollments
    """
    user = UserSerializer(read_only=True)
    user_id = serializers.CharField(write_only=True)
    course = CourseSerializer(read_only=True)
    course_id = serializers.CharField(write_only=True)
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    decided_by_name = serializers.ReadOnlyField(source='decided_by.name')

    class Meta:
        model = Enrollment
        fields = ['id', 'user', 'user_id', 'course', 'course_id', 'enrollment_date',
                  'status', 'status_display', 'decided_at', 'decided_by_name']
        read_only_fields = ['enrollment_date', 'decided_at']
    
    def create(self, validated_data):
        user_id = validated_data.pop('user_id')
        course_id = validated_data.pop('course_id')
        
        from ..models import User
        if User.objects.filter(id_no=user_id, user_type__in=User.STAFF_TYPES).exists():
            raise serializers.ValidationError(
                "Staff accounts are administrative and cannot enrol in courses.")

        # Check if an application already exists
        if Enrollment.objects.filter(user_id=user_id, course_id=course_id).exists():
            raise serializers.ValidationError("User has already applied for this course.")
        
        enrollment = Enrollment.objects.create(
            user_id=user_id,
            course_id=course_id,
            **validated_data
        )
        return enrollment


class CourseWithStudentsSerializer(serializers.ModelSerializer):
    """
    Course serializer that includes enrolled students
    """
    students = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['course_id', 'course_name', 'department', 'instructor',
                  'course_type', 'cross_listed_as', 'students']
        read_only_fields = ['department']

    def get_students(self, obj):
        # Only approved applicants are actually on the course.
        return UserSerializer(obj.approved_students, many=True).data