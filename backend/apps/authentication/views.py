# authentication/views.py - Authentication API views
from datetime import timedelta
import logging

from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django_ratelimit.decorators import ratelimit
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.models import SystemSettings

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Extract client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@ratelimit(key='ip', rate='15/min', method='POST', block=True)
def login_view(request):
    """
    Authenticate user with system password (or without password when require_password=False).
    Accepts optional `display_name` and persists it in session.
    """
    try:
        settings_obj = SystemSettings.get_settings()
        password = request.data.get('password')
        display_name = (request.data.get('display_name') or '').strip()[:60]

        if settings_obj.require_password:
            if not password:
                return Response(
                    {'error': 'Password is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not settings_obj.check_password(password):
                logger.warning(f"Failed login attempt from IP: {get_client_ip(request)}")
                return Response(
                    {'error': 'Invalid password'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

        if not request.session.session_key:
            request.session.create()

        request.session['authenticated'] = True
        request.session['auth_timestamp'] = timezone.now().isoformat()
        request.session['client_ip'] = get_client_ip(request)
        if display_name:
            request.session['display_name'] = display_name
        request.session.save()

        logger.info(f"Successful login from IP: {get_client_ip(request)}")

        return Response({
            'success': True,
            'message': 'Authentication successful',
            'require_password': settings_obj.require_password,
            'session_key': request.session.session_key,
            'display_name': request.session.get('display_name', ''),
            'is_admin': bool(request.session.get('is_admin', False)),
        })

    except Exception as e:
        logger.error(f"Login failed: {e}")
        return Response(
            {'error': 'Authentication failed'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def logout_view(request):
    """Clear user session and log out"""
    try:
        request.session.flush()
        logger.info("User logged out successfully")
        return Response({
            'success': True,
            'message': 'Logged out successfully'
        })
    except Exception as e:
        logger.error(f"Logout failed: {e}")
        return Response(
            {'error': 'Logout failed'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@ratelimit(key='ip', rate='15/min', method='POST', block=True)
def admin_login_view(request):
    """Authenticate current session as administrator for runtime settings panel."""
    try:
        settings_obj = SystemSettings.get_settings()
        admin_password = request.data.get('admin_password')
        if admin_password is None:
            admin_password = request.data.get('password')

        if not admin_password:
            return Response(
                {'error': 'Admin password is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not settings_obj.check_admin_password(str(admin_password)):
            logger.warning(f"Failed admin login attempt from IP: {get_client_ip(request)}")
            return Response(
                {'error': 'Неверный пароль администратора'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not request.session.session_key:
            request.session.create()

        request.session['is_admin'] = True
        request.session['admin_auth_timestamp'] = timezone.now().isoformat()
        request.session.save()

        logger.info(f"Successful admin login from IP: {get_client_ip(request)}")
        return Response({
            'success': True,
            'is_admin': True,
        })

    except Exception as e:
        logger.error(f"Admin login failed: {e}")
        return Response(
            {'error': 'Admin authentication failed'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def admin_logout_view(request):
    """Drop administrator privileges from current session without logging out."""
    try:
        request.session['is_admin'] = False
        request.session.pop('admin_auth_timestamp', None)
        request.session.save()
        return Response({
            'success': True,
            'is_admin': False,
        })
    except Exception as e:
        logger.error(f"Admin logout failed: {e}")
        return Response(
            {'error': 'Admin logout failed'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
def check_auth_view(request):
    """
    Check if user is authenticated and whether session has admin privileges.
    When `require_password` is False, auto-creates an authenticated session.
    """
    settings_obj = SystemSettings.get_settings()
    is_admin = bool(request.session.get('is_admin', False))

    if not settings_obj.require_password:
        if not request.session.session_key:
            request.session.create()
        request.session['authenticated'] = True
        if not request.session.get('auth_timestamp'):
            request.session['auth_timestamp'] = timezone.now().isoformat()
        request.session.save()
        return Response({
            'authenticated': True,
            'require_password': False,
            'is_admin': is_admin,
            'session_key': request.session.session_key,
            'display_name': request.session.get('display_name', ''),
        })

    is_authenticated = request.session.get('authenticated', False)

    if is_authenticated:
        auth_timestamp = request.session.get('auth_timestamp')
        if auth_timestamp:
            try:
                auth_time = timezone.datetime.fromisoformat(auth_timestamp)
                if timezone.is_naive(auth_time):
                    auth_time = timezone.make_aware(auth_time)
                if timezone.now() - auth_time > timedelta(hours=24):
                    request.session.flush()
                    is_authenticated = False
                    is_admin = False
            except (ValueError, TypeError):
                request.session.flush()
                is_authenticated = False
                is_admin = False

    return Response({
        'authenticated': is_authenticated,
        'require_password': True,
        'is_admin': is_admin,
        'session_key': request.session.session_key if is_authenticated else None,
        'display_name': request.session.get('display_name', '') if is_authenticated else '',
    })
