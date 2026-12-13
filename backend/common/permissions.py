from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Restrict object access to the owning user."""

    def has_object_permission(self, request, view, obj) -> bool:
        owner = getattr(obj, "user", None)
        if owner is not None:
            return owner == request.user
        return obj == request.user
