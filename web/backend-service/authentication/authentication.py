"""
Custom JWT authentication for the EMG Rehab system.

Our users are custom Physiotherapist and Patient models in data_access,
not Django's built-in auth.User. This class extracts the Bearer token
from the Authorization header, verifies it with SimpleJWT's AccessToken,
loads the user from the database, and attaches a lightweight principal
object to request.user.
"""

from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from data_access.models import Physiotherapist, Patient


class AuthPrincipal:
    """
    Lightweight principal object representing the authenticated user.
    Django and DRF check request.user.is_authenticated to decide if the
    request is logged in.
    """

    def __init__(self, role, user_id, instance):
        self.is_authenticated = True
        self.role = role
        self.id = user_id
        # The underlying Physiotherapist or Patient model instance.
        self.instance = instance

    @property
    def is_anonymous(self):
        return False

    def __str__(self):
        return f"{self.role}:{self.id}"


class RoleTokenAuthentication(BaseAuthentication):
    """
    DRF authentication class.
    Looks for: "Authorization: Bearer <access_token>"
    """

    keyword = "Bearer"

    def authenticate(self, request):
        auth_header = get_authorization_header(request).split()

        # No header supplied: return None so DRF treats as unauthenticated.
        if not auth_header:
            return None

        # Check format: must be two items ("Bearer", "<token>")
        if len(auth_header) == 1:
            raise AuthenticationFailed("Invalid token header. No credentials provided.")
        elif len(auth_header) > 2:
            raise AuthenticationFailed("Invalid token header. Token string should not contain spaces.")

        prefix = auth_header[0].decode("utf-8")
        if prefix != self.keyword:
            # Not a Bearer token; ignore it so another auth class could handle it if present.
            return None

        raw_token = auth_header[1].decode("utf-8")

        # Validate the token using SimpleJWT AccessToken
        try:
            token = AccessToken(raw_token)
        except (TokenError, InvalidToken):
            raise AuthenticationFailed("Invalid or expired token.")

        # Extract custom claims added during login
        role = token.payload.get("role")
        user_id = token.payload.get("user_id")

        if not role or user_id is None:
            raise AuthenticationFailed("Token missing user credentials.")

        # Fetch the user instance according to the role claim
        if role == "physiotherapist":
            try:
                user_instance = Physiotherapist.objects.get(pk=user_id)
            except Physiotherapist.DoesNotExist:
                raise AuthenticationFailed("User not found.")
        elif role == "patient":
            try:
                user_instance = Patient.objects.get(pk=user_id)
            except Patient.DoesNotExist:
                raise AuthenticationFailed("User not found.")
        else:
            raise AuthenticationFailed("Invalid role.")

        principal = AuthPrincipal(role=role, user_id=user_id, instance=user_instance)
        return (principal, token)

    def authenticate_header(self, request):
        # Tells DRF to return a 401 WWW-Authenticate: Bearer header when unauthorized.
        return self.keyword
