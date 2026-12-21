"""
Role-based permission classes for the EMG Rehab API.

These classes inspect request.user (the AuthPrincipal attached by
RoleTokenAuthentication) to enforce role-based access control.
"""

from rest_framework.permissions import BasePermission


class IsPhysiotherapist(BasePermission):
    """
    Grants access only to authenticated users with the 'physiotherapist' role.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and getattr(request.user, "role", None) == "physiotherapist"
        )


class IsPatient(BasePermission):
    """
    Grants access only to authenticated users with the 'patient' role.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and getattr(request.user, "role", None) == "patient"
        )
