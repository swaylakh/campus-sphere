"""
Shared role checks.

The three tiers are distinct in what they may do:

- **Developer** owns the campus *catalogue*. Only a developer creates, edits or
  deletes the things everyone else operates on -- courses, hostels, rooms, clubs
  -- and manages user accounts.
- **Maintainer** *operates* that catalogue: approving course applications and
  club join requests, allocating hostel rooms, and enrolling students in
  courses that already exist. A maintainer creates nothing.
- **Regular user** acts only on themselves.

Club leaders are a separate, non-staff authority: they run their own club and
its events regardless of these tiers (see api/views/club_views.py).
"""

from rest_framework import permissions

ADMIN_TYPES = ('developer', 'maintainer')


def is_campus_admin(user):
    """Developer or maintainer: may operate the catalogue."""
    return getattr(user, 'user_type', None) in ADMIN_TYPES


def is_developer(user):
    """Developer only: may change the catalogue itself."""
    return getattr(user, 'user_type', None) == 'developer'


class IsCampusAdmin(permissions.BasePermission):
    """Any staff account."""
    message = 'This action is restricted to campus staff.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and is_campus_admin(request.user)


class IsDeveloper(permissions.BasePermission):
    """Developers only."""
    message = 'Only a developer can perform this action.'

    def has_permission(self, request, view):
        return request.user.is_authenticated and is_developer(request.user)


class IsDeveloperOrReadOnly(permissions.BasePermission):
    """
    Anyone signed in may read; only a developer may create, edit or delete.

    Used for the catalogue models -- Course, Hostel, Room, Club -- which
    maintainers operate but do not author.
    """
    message = ('Only a developer can add or change this. Maintainers can '
               'approve applications and assign students to existing records.')

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and is_developer(request.user)
