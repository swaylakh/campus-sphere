from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views.user_views import UserViewSet, RegisterView, LogoutView
from .views.course_views import CourseViewSet, EnrollmentViewSet
from .views.hostel_views import HostelViewSet, RoomViewSet, OccupancyViewSet
from .views.club_views import ClubViewSet, ClubMembershipViewSet
from .views.event_views import EventViewSet, EventParticipationViewSet

# Create a router for viewsets
router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'courses', CourseViewSet, basename='course')
router.register(r'enrollments', EnrollmentViewSet)
router.register(r'hostels', HostelViewSet)
router.register(r'rooms', RoomViewSet)
router.register(r'occupancies', OccupancyViewSet)
router.register(r'clubs', ClubViewSet)
router.register(r'club-memberships', ClubMembershipViewSet)
router.register(r'events', EventViewSet)
router.register(r'event-participations', EventParticipationViewSet)

urlpatterns = [
    # JWT Authentication
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),

    # API Endpoints
    path('', include(router.urls)),
]
