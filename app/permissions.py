
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsManagerOrReadOnly(BasePermission):
    """
    Allows anyone to read (GET, HEAD, OPTIONS).
    Only authenticated managers can create, update, or delete.
    """

    def has_permission(self, request, view):

        # Allow read-only requests
        if request.method in SAFE_METHODS:
            return True

        # Only authenticated managers can modify data
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "MANAGER"
        )
