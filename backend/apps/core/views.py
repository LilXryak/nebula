# apps/core/views.py - Core application views including config, settings, and health check
import logging
import sys
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.models import SystemSettings

logger = logging.getLogger(__name__)


def _parse_bool(value, field_name):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ('true', '1', 'yes'):
            return True
        if lowered in ('false', '0', 'no'):
            return False
    raise ValueError(f"Invalid boolean value for {field_name}")


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
def public_config(request):
    """
    Public runtime configuration endpoint: GET /api/config/
    Returns site name, auth requirement, room defaults, and WebRTC ICE servers.
    """
    try:
        settings_obj = SystemSettings.get_settings()
        return Response(settings_obj.to_public_config())
    except Exception as e:
        logger.error(f"Failed to load public config: {e}")
        return Response(
            {'error': 'Failed to load configuration'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET', 'PATCH'])
@permission_classes([AllowAny])
@csrf_exempt
def system_settings_view(request):
    """
    Runtime settings management endpoint: GET/PATCH /api/settings/
    Requires admin session authentication (`request.session['is_admin'] == True`).
    """
    try:
        settings_obj = SystemSettings.get_settings()

        if not request.session.get('is_admin'):
            return Response(
                {
                    'error': 'Требуется пароль администратора',
                    'code': 'ADMIN_REQUIRED',
                },
                status=status.HTTP_403_FORBIDDEN
            )

        if request.method == 'GET':
            return Response(settings_obj.to_admin_dict())

        # PATCH
        data = request.data or {}

        if 'site_name' in data:
            site_name = str(data['site_name']).strip()
            if not site_name:
                return Response(
                    {'error': 'Site name cannot be empty'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            settings_obj.site_name = site_name[:120]

        if 'require_password' in data:
            try:
                settings_obj.require_password = _parse_bool(data['require_password'], 'require_password')
            except ValueError as exc:
                return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if 'allow_public_rooms' in data:
            try:
                settings_obj.allow_public_rooms = _parse_bool(data['allow_public_rooms'], 'allow_public_rooms')
            except ValueError as exc:
                return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if 'default_max_participants' in data:
            try:
                max_p = int(data['default_max_participants'])
            except (TypeError, ValueError):
                return Response(
                    {'error': 'default_max_participants must be an integer'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not (2 <= max_p <= 30):
                return Response(
                    {'error': 'default_max_participants must be between 2 and 30'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            settings_obj.default_max_participants = max_p

        if 'room_expiry_hours' in data:
            try:
                expiry_h = int(data['room_expiry_hours'])
            except (TypeError, ValueError):
                return Response(
                    {'error': 'room_expiry_hours must be an integer'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not (1 <= expiry_h <= 720):
                return Response(
                    {'error': 'room_expiry_hours must be between 1 and 720'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            settings_obj.room_expiry_hours = expiry_h

        if 'ice_servers_json' in data:
            ice_val = data['ice_servers_json']
            if ice_val is None or ice_val == '':
                ice_val = []
            if not isinstance(ice_val, list):
                return Response(
                    {'error': 'ice_servers_json must be a list of ICE server objects'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            validated_ice = []
            for item in ice_val:
                if not isinstance(item, dict) or not item.get('urls'):
                    return Response(
                        {'error': 'Each ICE server entry must be an object containing "urls"'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                entry = {'urls': item['urls']}
                if item.get('username'):
                    entry['username'] = str(item['username'])
                if item.get('credential'):
                    entry['credential'] = str(item['credential'])
                validated_ice.append(entry)
            settings_obj.ice_servers_json = validated_ice

        new_password = data.get('new_password')
        if new_password is not None and str(new_password) != '':
            raw_pwd = str(new_password)
            if len(raw_pwd) < 4:
                return Response(
                    {'error': 'Password must be at least 4 characters long'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            settings_obj.set_password(raw_pwd)

        new_admin_password = data.get('new_admin_password')
        if new_admin_password is not None and str(new_admin_password) != '':
            raw_admin_pwd = str(new_admin_password)
            if len(raw_admin_pwd) < 4:
                return Response(
                    {'error': 'Admin password must be at least 4 characters long'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            settings_obj.set_admin_password(raw_admin_pwd)

        settings_obj.save()

        # Ensure current session stays authenticated if password was just enabled
        if settings_obj.require_password and not request.session.get('authenticated'):
            if not request.session.session_key:
                request.session.create()
            request.session['authenticated'] = True
            request.session['auth_timestamp'] = timezone.now().isoformat()
            request.session.save()

        response_data = settings_obj.to_admin_dict()
        response_data['success'] = True
        return Response(response_data)

    except Exception as e:
        logger.error(f"System settings endpoint failed: {e}")
        return Response(
            {'error': 'Failed to process settings'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@require_http_methods(["GET"])
@csrf_exempt
def health_check(request):
    """
    Health check endpoint for monitoring system status.
    Returns detailed health information about various components.
    """
    try:
        health_data = {
            'status': 'healthy',
            'timestamp': timezone.now().isoformat(),
            'version': getattr(settings, 'VERSION', '2.0.0'),
            'environment': 'production' if not settings.DEBUG else 'development',
            'checks': {}
        }

        overall_status = True

        # Database health check
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            health_data['checks']['database'] = {
                'status': 'healthy',
                'message': 'Database connection successful'
            }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            health_data['checks']['database'] = {
                'status': 'unhealthy',
                'message': f'Database connection failed: {str(e)}'
            }
            overall_status = False

        # Cache health check
        try:
            cache.set('health_check', 'test', 30)
            cached_value = cache.get('health_check')
            if cached_value == 'test':
                health_data['checks']['cache'] = {
                    'status': 'healthy',
                    'message': 'Cache connection successful'
                }
            else:
                raise Exception("Cache test failed")
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            health_data['checks']['cache'] = {
                'status': 'unhealthy',
                'message': f'Cache connection failed: {str(e)}'
            }
            overall_status = False

        # System resources check
        try:
            import psutil
            memory_usage = psutil.virtual_memory().percent
            cpu_usage = psutil.cpu_percent(interval=0.1)
            disk_usage = psutil.disk_usage('/').percent

            health_data['checks']['system'] = {
                'status': 'healthy' if memory_usage < 90 and cpu_usage < 90 and disk_usage < 90 else 'warning',
                'memory_usage': f"{memory_usage}%",
                'cpu_usage': f"{cpu_usage}%",
                'disk_usage': f"{disk_usage}%"
            }

            if memory_usage > 95 or cpu_usage > 95 or disk_usage > 95:
                overall_status = False
        except ImportError:
            health_data['checks']['system'] = {
                'status': 'unavailable',
                'message': 'psutil not installed - system metrics unavailable'
            }
        except Exception as e:
            logger.error(f"System health check failed: {e}")
            health_data['checks']['system'] = {
                'status': 'unhealthy',
                'message': f'System check failed: {str(e)}'
            }

        # WebSocket/Channels check
        try:
            from channels.layers import get_channel_layer
            channel_layer = get_channel_layer()
            if channel_layer:
                health_data['checks']['websocket'] = {
                    'status': 'healthy',
                    'message': 'WebSocket layer available'
                }
            else:
                raise Exception("Channel layer not configured")
        except Exception as e:
            logger.error(f"WebSocket health check failed: {e}")
            health_data['checks']['websocket'] = {
                'status': 'unhealthy',
                'message': f'WebSocket check failed: {str(e)}'
            }
            overall_status = False

        health_data['status'] = 'healthy' if overall_status else 'unhealthy'
        status_code = 200 if overall_status else 503
        return JsonResponse(health_data, status=status_code)

    except Exception as e:
        logger.error(f"Health check endpoint failed: {e}")
        return JsonResponse({
            'status': 'error',
            'message': 'Health check failed',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)


@require_http_methods(["GET"])
@csrf_exempt
def system_info(request):
    """
    System information endpoint for monitoring and debugging.
    Only available in DEBUG mode or to authenticated users.
    """
    if not settings.DEBUG and not request.session.get('authenticated'):
        return JsonResponse({'error': 'Access denied'}, status=403)

    try:
        system_data = {
            'python_version': sys.version,
            'django_version': __import__('django').get_version(),
            'debug_mode': settings.DEBUG,
            'timezone': str(timezone.get_current_timezone()),
            'database_engine': settings.DATABASES['default']['ENGINE'],
            'installed_apps': list(settings.INSTALLED_APPS),
            'middleware': list(settings.MIDDLEWARE),
        }

        if settings.DEBUG:
            system_data.update({
                'secret_key_length': len(settings.SECRET_KEY),
                'allowed_hosts': settings.ALLOWED_HOSTS,
                'static_url': settings.STATIC_URL,
                'media_url': settings.MEDIA_URL,
            })

        return JsonResponse(system_data)

    except Exception as e:
        logger.error(f"System info endpoint failed: {e}")
        return JsonResponse({
            'error': 'Failed to retrieve system information',
            'message': str(e)
        }, status=500)


@require_http_methods(["GET"])
@csrf_exempt
def metrics(request):
    """Basic metrics endpoint for monitoring."""
    try:
        from apps.core.models import RoomActivityLog

        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        last_day = now - timedelta(days=1)

        metrics_data = {
            'timestamp': now.isoformat(),
            'rooms': {
                'created_last_hour': RoomActivityLog.objects.filter(
                    action='created',
                    timestamp__gte=last_hour
                ).count(),
                'created_last_day': RoomActivityLog.objects.filter(
                    action='created',
                    timestamp__gte=last_day
                ).count(),
                'total_created': RoomActivityLog.objects.filter(
                    action='created'
                ).count(),
            },
            'users': {
                'joined_last_hour': RoomActivityLog.objects.filter(
                    action='joined',
                    timestamp__gte=last_hour
                ).count(),
                'joined_last_day': RoomActivityLog.objects.filter(
                    action='joined',
                    timestamp__gte=last_day
                ).count(),
            }
        }

        return JsonResponse(metrics_data)

    except Exception as e:
        logger.error(f"Metrics endpoint failed: {e}")
        return JsonResponse({
            'error': 'Failed to retrieve metrics',
            'message': str(e)
        }, status=500)


@ensure_csrf_cookie
@require_http_methods(["GET"])
def get_csrf_token(request):
    """Get CSRF token for API requests"""
    token = get_token(request)
    return JsonResponse({'csrfToken': token})


def get_client_ip(request):
    """Extract client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
