"""
Views for the AuthAPI.

Implements the four authentication services from SDD section 4:
1. login: Authenticates users, enforces lockout, and issues JWT tokens.
2. refresh: Rotates refresh tokens and delivers new access tokens.
3. logout: Blacklists the refresh token and clears the auth cookie.
4. checkToken: Verifies the validity of an access token.
"""

from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db.models import F
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from data_access.models import Patient, Physiotherapist
from .audit import audit_event
from .authentication import RoleTokenAuthentication

# Cookie name used for delivering refresh tokens to physiotherapists (web dashboard)
REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/auth/"


def _set_refresh_cookie(response, value):
    """
    Set the physiotherapist refresh-token cookie. All flags live here (used by login and refresh).
    - HttpOnly, Secure, SameSite: SDD 3.5 Authentication.
    - Secure follows USE_HTTPS (explicit switch, no longer tied to DEBUG).
    - SameSite=Strict: the dashboard and the API are the same site (SDD 3.7), so the
      dashboard's own refresh request still carries the cookie.
    """
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=value,
        httponly=True,
        secure=settings.USE_HTTPS,
        samesite="Strict",
        path=REFRESH_COOKIE_PATH,
        max_age=30 * 60,  # 30 minutes (SDD 3.5 inactivity logout)
    )

# CSRF protection for cookie-based endpoints (SDD 3.5 Table 2).
# When the refresh token arrives in a cookie, the request must carry this custom
# header. A cross-site form cannot add custom headers, and a cross-site fetch that
# adds one is stopped by the CORS preflight. Body-based requests (Unity game) carry
# no cookie and are not affected.
CSRF_HEADER = "HTTP_X_REQUESTED_WITH"
CSRF_HEADER_VALUE = "XMLHttpRequest"


def _cookie_csrf_rejected(request):
    """Return a 403 Response if a refresh cookie is sent without the CSRF header, else None."""
    # Only a non-empty cookie counts: an empty (deleted) cookie carries no token.
    has_refresh_cookie = bool(
        request.COOKIES.get(REFRESH_COOKIE_NAME) or request.COOKIES.get("refresh")
    )
    if has_refresh_cookie and request.META.get(CSRF_HEADER) != CSRF_HEADER_VALUE:
        return Response(
            {"detail": "CSRF check failed."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return None


# ---------------------------------------------------------------------------
# 1. Login View: POST /api/auth/login/
# ---------------------------------------------------------------------------
class LoginView(APIView):
    """
    POST /api/auth/login/
    Body: {"username": "...", "password": "...", "role": "physiotherapist" | "patient"}

    Validates credentials, guards against brute-force attacks via atomic lockout,
    and returns an access token + delivers a refresh token (via cookie for physio,
    via JSON body for patient).
    """

    authentication_classes = []
    permission_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        username = request.data.get("username", "").strip()
        password = request.data.get("password", "")
        role = request.data.get("role", "").strip().lower()

        # Input validation: all three fields must be supplied
        if not username or not password or role not in ("physiotherapist", "patient"):
            return Response(
                {"detail": "username, password, and a valid role ('physiotherapist' or 'patient') are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Select the target model based on the requested role
        model = Physiotherapist if role == "physiotherapist" else Patient

        # 1. Lookup the user
        try:
            user = model.objects.get(username=username)
        except model.DoesNotExist:
            user = None

        # 2. Unknown username: run dummy password check so timing matches a real lookup
        if user is None:
            check_password(password, make_password("dummy_password_timing_check"))
            audit_event("login", "failed")
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        now = timezone.now()

        # 3. Check if account is currently locked
        if user.locked_until and user.locked_until > now:
            audit_event("login", "locked", role, user.pk)
            return Response(
                {"detail": "Account temporarily locked. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        # If previous lockout period has passed, reset the lock
        if user.locked_until and user.locked_until <= now:
            model.objects.filter(pk=user.pk).update(failed_attempts=0, locked_until=None)
            user.failed_attempts = 0
            user.locked_until = None

        # 4. Check password against stored hash
        if not user.check_password(password):
            # First, increment failed_attempts atomically to avoid stale reads (SDD sync issue 9)
            model.objects.filter(pk=user.pk).update(failed_attempts=F("failed_attempts") + 1)
            # Read the fresh value directly from the database
            current_attempts = model.objects.values_list("failed_attempts", flat=True).get(pk=user.pk)
            audit_event("login", "failed", role, user.pk)
            if current_attempts >= settings.MAX_FAILED_LOGINS:
                lockout_end = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
                model.objects.filter(pk=user.pk).update(locked_until=lockout_end)
                audit_event("account_locked", "ok", role, user.pk)

            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # 5. Success: reset failed attempts and lockout
        model.objects.filter(pk=user.pk).update(failed_attempts=0, locked_until=None)
        audit_event("login", "ok", role, user.pk)

        # 6. Generate SimpleJWT tokens with custom claims (user_id and role)
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        access_token = str(refresh.access_token)

        # 7. Delivery: cookie for physiotherapist, body for patient
        if role == "physiotherapist":
            data = {
                "access": access_token,
                "role": role,
                "user_id": user.pk,
            }
            response = Response(data, status=status.HTTP_200_OK)
            _set_refresh_cookie(response, str(refresh))
            return response
        else:
            # Patient: Unity game keeps tokens in memory
            data = {
                "access": access_token,
                "refresh": str(refresh),
                "role": role,
                "user_id": user.pk,
            }
            return Response(data, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# 2. Refresh Token View: POST /api/auth/refresh/
# ---------------------------------------------------------------------------
class RefreshTokenView(APIView):
    """
    POST /api/auth/refresh/
    Reads refresh token from cookie or body {"refresh": "..."}.
    Validates token, checks user still exists, rotates token, and returns new access token.
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        # Cookie-based requests must carry the CSRF header
        rejected = _cookie_csrf_rejected(request)
        if rejected is not None:
            return rejected

        # Read from cookie (physiotherapist) or JSON body (patient)
        cookie_refresh = (
            request.COOKIES.get(REFRESH_COOKIE_NAME)
            or request.COOKIES.get("refresh")
        )
        token_from_cookie = bool(cookie_refresh)
        raw_refresh = cookie_refresh or request.data.get("refresh")

        if not raw_refresh:
            return Response(
                {"detail": "Refresh token required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Validate refresh token and check if blacklisted/expired
        try:
            refresh = RefreshToken(raw_refresh)
        except (TokenError, InvalidToken):
            return Response(
                {"detail": "Invalid or expired token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Verify user still exists in the database
        role = refresh.payload.get("role")
        user_id = refresh.payload.get("user_id")

        if not role or user_id is None:
            return Response(
                {"detail": "Token missing user credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # The physiotherapist's refresh token lives only in the HttpOnly cookie
        # (SDD 3.5). Refusing it from the body stops a cross-site form from
        # planting another physiotherapist's session cookie (login CSRF).
        # Same generic message as an invalid token, so nothing leaks.
        if role == "physiotherapist" and not token_from_cookie:
            return Response(
                {"detail": "Invalid or expired token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if role == "physiotherapist":
            user_exists = Physiotherapist.objects.filter(pk=user_id).exists()
        elif role == "patient":
            user_exists = Patient.objects.filter(pk=user_id).exists()
        else:
            user_exists = False

        if not user_exists:
            return Response(
                {"detail": "User no longer exists."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Rotate refresh token: blacklist the old one and generate new jti/exp/iat
        try:
            refresh.blacklist()
        except AttributeError:
            pass

        refresh.set_jti()
        refresh.set_exp()
        refresh.set_iat()
        try:
            refresh.outstand()
        except Exception:
            pass

        new_access = str(refresh.access_token)
        new_refresh = str(refresh)

        # Deliver using the same delivery rule as login
        if role == "physiotherapist":
            data = {
                "access": new_access,
                "role": role,
                "user_id": user_id,
            }
            response = Response(data, status=status.HTTP_200_OK)
            _set_refresh_cookie(response, new_refresh)
            return response
        else:
            data = {
                "access": new_access,
                "refresh": new_refresh,
                "role": role,
                "user_id": user_id,
            }
            return Response(data, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# 3. Logout View: POST /api/auth/logout/
# ---------------------------------------------------------------------------
class LogoutView(APIView):
    """
    POST /api/auth/logout/
    Blacklists the refresh token (from cookie or body), clears cookie, returns 204.
    If token is missing or already invalid, still returns 204.
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        # Cookie-based requests must carry the CSRF header
        rejected = _cookie_csrf_rejected(request)
        if rejected is not None:
            return rejected

        raw_refresh = (
            request.COOKIES.get(REFRESH_COOKIE_NAME)
            or request.COOKIES.get("refresh")
            or request.data.get("refresh")
        )

        if raw_refresh:
            try:
                token = RefreshToken(raw_refresh)
                token.blacklist()
            except Exception:
                # Token already blacklisted, expired, or malformed: proceed cleanly
                pass

        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH, samesite="Strict")
        response.delete_cookie("refresh", path=REFRESH_COOKIE_PATH, samesite="Strict")
        return response


# ---------------------------------------------------------------------------
# 4. Check Token View: POST /api/auth/check/
# ---------------------------------------------------------------------------
class CheckTokenView(APIView):
    """
    POST /api/auth/check/
    Header: "Authorization: Bearer <access_token>"
    Uses RoleTokenAuthentication.
    If valid: 200 {"valid": True, "role": "...", "user_id": ...}
    If invalid or expired: 401 {"valid": False}
    """

    authentication_classes = [RoleTokenAuthentication]
    permission_classes = []

    def handle_exception(self, exc):
        # Map any authentication error directly to 401 with {"valid": False}
        if isinstance(exc, (AuthenticationFailed, NotAuthenticated, InvalidToken)):
            return Response({"valid": False}, status=status.HTTP_401_UNAUTHORIZED)
        return super().handle_exception(exc)

    def post(self, request):
        if not request.user or not getattr(request.user, "is_authenticated", False):
            return Response({"valid": False}, status=status.HTTP_401_UNAUTHORIZED)

        return Response(
            {
                "valid": True,
                "role": request.user.role,
                "user_id": request.user.id,
            },
            status=status.HTTP_200_OK,
        )

    def get(self, request):
        return self.post(request)
