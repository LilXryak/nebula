# rooms/views.py - Room management API views
import base64
import io
import logging
from functools import wraps

import qrcode
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django_ratelimit.decorators import ratelimit
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.models import SystemSettings
from apps.core.views import get_client_ip
from apps.rooms.models import Room, RoomManager, RoomMessage

logger = logging.getLogger(__name__)


def _parse_bool(val, default=False):
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        lowered = val.strip().lower()
        if lowered in ('true', '1', 'yes', 'on'):
            return True
        if lowered in ('false', '0', 'no', 'off'):
            return False
    return bool(val)


def _broadcast_room_event(room_id, event_payload):
    """Send an event to all WebSocket clients connected to a room."""
    try:
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(f'room_{room_id}', event_payload)
    except Exception as e:
        logger.warning(f"Failed to broadcast WS event to room {room_id}: {e}")


def require_auth(view_func):
    """
    Decorator to enforce session auth when `SystemSettings.require_password` is True.
    When `require_password` is False, ensures an active session exists and proceeds.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        settings_obj = SystemSettings.get_settings()
        if not settings_obj.require_password:
            if not request.session.session_key:
                request.session.create()
            if not request.session.get('authenticated'):
                request.session['authenticated'] = True
                request.session['auth_timestamp'] = timezone.now().isoformat()
                request.session.save()
            return view_func(request, *args, **kwargs)

        if not request.session.get('authenticated'):
            logger.warning(f"Unauthenticated access attempt to {request.path}")
            return Response(
                {'error': 'Authentication required', 'code': 'AUTH_REQUIRED'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return view_func(request, *args, **kwargs)
    return wrapper


def require_room_access(view_func):
    """
    Room-level access decorator allowing:
    - Authenticated users (or anyone when `require_password=False`)
    - Guests whose session contains `room_id` in `guest_rooms`
    - Guests accessing a room with `allow_guest_join=True` and no passcode
    """
    @wraps(view_func)
    def wrapper(request, room_id, *args, **kwargs):
        room = RoomManager.get_room(room_id)
        if not room:
            return Response(
                {'error': 'Room not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        settings_obj = SystemSettings.get_settings()
        if not settings_obj.require_password:
            if not request.session.session_key:
                request.session.create()
            if not request.session.get('authenticated'):
                request.session['authenticated'] = True
                request.session['auth_timestamp'] = timezone.now().isoformat()
                request.session.save()
            request.room_obj = room
            return view_func(request, room_id, *args, **kwargs)

        if request.session.get('authenticated'):
            request.room_obj = room
            return view_func(request, room_id, *args, **kwargs)

        rid = str(room.room_id)
        guest_rooms = list(request.session.get('guest_rooms') or [])
        if rid in guest_rooms:
            request.room_obj = room
            return view_func(request, room_id, *args, **kwargs)

        if room.allow_guest_join and not room.has_passcode:
            if not request.session.session_key:
                request.session.create()
            guest_rooms.append(rid)
            request.session['guest_rooms'] = guest_rooms[-50:]
            request.session.save()
            request.room_obj = room
            return view_func(request, room_id, *args, **kwargs)

        logger.warning(f"Unauthorized room access attempt to {request.path}")
        return Response(
            {'error': 'Authentication required', 'code': 'AUTH_REQUIRED'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    return wrapper


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
@require_auth
def list_rooms(request):
    """
    List active workspace channels and public temporary rooms.
    Auto-creates 2 starter permanent channels on first call if none exist.
    """
    try:
        grouped = RoomManager.list_public_rooms_grouped()
        return Response(grouped)
    except Exception as e:
        logger.error(f"Failed to list rooms: {e}")
        return Response(
            {'error': 'Failed to load rooms'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
def lookup_room(request, code):
    """
    Public preview of a room by `short_code` or `room_id` (no auth required).
    Used by guest pre-lobby `/join/:code`.
    """
    try:
        room = RoomManager.get_room(code)
        if not room:
            return Response(
                {'error': 'Room not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        participants = RoomManager.get_participants_list(str(room.room_id))
        return Response({
            'room_id': str(room.room_id),
            'short_code': room.short_code,
            'name': room.name,
            'room_type': room.room_type,
            'is_permanent': room.is_permanent,
            'allow_guest_join': room.allow_guest_join,
            'has_passcode': room.has_passcode,
            'participant_count': len(participants),
            'max_participants': room.max_participants,
        })
    except Exception as e:
        logger.error(f"Failed to lookup room {code}: {e}")
        return Response(
            {'error': 'Failed to lookup room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@require_auth
@ratelimit(key='ip', rate='30/min', method='POST', block=True)
def create_room(request):
    """Create a new permanent channel or temporary video/voice/chat room."""
    try:
        data = request.data or {}
        client_ip = get_client_ip(request)

        name = str(data.get('name', '') or '').strip()[:120]
        room_type = str(
            data.get('room_type', Room.ROOM_TYPE_VIDEO) or Room.ROOM_TYPE_VIDEO
        ).strip().lower()
        valid_types = (Room.ROOM_TYPE_CHAT, Room.ROOM_TYPE_VOICE, Room.ROOM_TYPE_VIDEO)
        if room_type not in valid_types:
            return Response(
                {'error': "room_type must be 'chat', 'voice', or 'video'"},
                status=status.HTTP_400_BAD_REQUEST
            )

        max_participants = data.get('max_participants')
        if max_participants is not None and max_participants != '':
            try:
                max_participants = int(max_participants)
            except (TypeError, ValueError):
                return Response(
                    {'error': 'max_participants must be an integer'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not (2 <= max_participants <= 30):
                return Response(
                    {'error': 'max_participants must be between 2 and 30'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            max_participants = None

        is_permanent = _parse_bool(data.get('is_permanent'), default=False)
        if 'is_public' in data:
            is_public = _parse_bool(data.get('is_public'), default=is_permanent)
        else:
            is_public = is_permanent

        if 'allow_guest_join' in data and data.get('allow_guest_join') is not None:
            allow_guest_join = _parse_bool(data.get('allow_guest_join'), default=not is_permanent)
        else:
            allow_guest_join = not is_permanent

        passcode = str(data.get('passcode', '') or '').strip()

        logger.info(f"Creating {room_type} room (permanent={is_permanent}) for IP: {client_ip}")
        room = RoomManager.create_room(
            creator_ip=client_ip,
            name=name,
            room_type=room_type,
            max_participants=max_participants,
            is_public=is_public,
            is_permanent=is_permanent,
            allow_guest_join=allow_guest_join,
            passcode=passcode or None,
        )

        # Generate QR code for room join link
        room_url = f"{request.build_absolute_uri('/')}join/{room.short_code}"

        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(room_url)
        qr.make(fit=True)

        qr_image = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        qr_image.save(buffer, format='PNG')
        qr_code_data = base64.b64encode(buffer.getvalue()).decode()

        response_data = {
            'room_id': str(room.room_id),
            'short_code': room.short_code,
            'name': room.name,
            'room_type': room.room_type,
            'is_public': room.is_public,
            'is_permanent': room.is_permanent,
            'allow_guest_join': room.allow_guest_join,
            'has_passcode': room.has_passcode,
            'room_url': room_url,
            'qr_code': f"data:image/png;base64,{qr_code_data}",
            'created_at': room.created_at.isoformat(),
            'expires_at': room.expires_at.isoformat() if room.expires_at else None,
            'max_participants': room.max_participants,
        }

        logger.info(f"Room created successfully: {room.room_id}")
        return Response(response_data, status=status.HTTP_201_CREATED)

    except Exception as e:
        logger.error(f"Room creation failed: {e}")
        return Response(
            {'error': 'Failed to create room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
@require_room_access
def get_room(request, room_id):
    """Get room information, active participants, and message count."""
    try:
        room = request.room_obj
        participants = RoomManager.get_participants_list(str(room.room_id))
        message_count = room.messages.count()

        response_data = {
            'room_id': str(room.room_id),
            'short_code': room.short_code,
            'name': room.name,
            'room_type': room.room_type,
            'is_active': room.is_active,
            'is_public': room.is_public,
            'is_permanent': room.is_permanent,
            'allow_guest_join': room.allow_guest_join,
            'has_passcode': room.has_passcode,
            'participant_count': len(participants),
            'max_participants': room.max_participants,
            'participants': participants,
            'message_count': message_count,
            'created_at': room.created_at.isoformat(),
            'expires_at': room.expires_at.isoformat() if room.expires_at else None,
        }

        return Response(response_data)

    except Exception as e:
        logger.error(f"Failed to retrieve room {room_id}: {e}")
        return Response(
            {'error': 'Failed to retrieve room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
@require_room_access
def get_room_messages(request, room_id):
    """
    Get room messages ordered by created_at ASC.
    Supports `?q=` (icontains search on text & attachment_name) and `?pinned=true`.
    """
    try:
        room = request.room_obj
        try:
            limit = int(request.query_params.get('limit', 100))
        except (TypeError, ValueError):
            limit = 100

        query = request.query_params.get('q', '').strip() or None
        pinned_only = _parse_bool(request.query_params.get('pinned'), default=False)

        messages = RoomManager.get_recent_messages(
            room,
            limit=limit,
            query=query,
            pinned_only=pinned_only,
        )
        return Response({
            'room_id': str(room.room_id),
            'messages': messages,
            'count': len(messages),
        })

    except Exception as e:
        logger.error(f"Failed to retrieve messages for room {room_id}: {e}")
        return Response(
            {'error': 'Failed to retrieve room messages'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
@csrf_exempt
@require_room_access
@ratelimit(key='ip', rate='60/min', method='POST', block=True)
def upload_attachment(request, room_id):
    """
    Upload a file, image, or voice message (up to MAX_UPLOAD_MB, default 20MB)
    and broadcast the resulting chat_message to all room WebSocket peers.
    """
    try:
        room = request.room_obj
        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response(
                {'error': 'File is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        max_mb = int(getattr(settings, 'MAX_UPLOAD_MB', 20))
        max_bytes = max_mb * 1024 * 1024
        if uploaded_file.size > max_bytes:
            return Response(
                {
                    'error': f'Размер файла превышает лимит {max_mb} МБ',
                    'code': 'FILE_TOO_LARGE',
                },
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
            )

        text = str(request.data.get('text', '') or '').strip()
        if len(text) > 4000:
            return Response(
                {'error': 'Message text exceeds maximum length of 4000 characters'},
                status=status.HTTP_400_BAD_REQUEST
            )

        mime = (getattr(uploaded_file, 'content_type', '') or 'application/octet-stream')[:120]
        raw_type = str(request.data.get('attachment_type', '') or '').strip().lower()
        if raw_type in (
            RoomMessage.ATTACHMENT_IMAGE,
            RoomMessage.ATTACHMENT_FILE,
            RoomMessage.ATTACHMENT_VOICE,
        ):
            attachment_type = raw_type
        elif mime.startswith('image/'):
            attachment_type = RoomMessage.ATTACHMENT_IMAGE
        elif mime.startswith('audio/'):
            attachment_type = RoomMessage.ATTACHMENT_VOICE
        else:
            attachment_type = RoomMessage.ATTACHMENT_FILE

        voice_duration = None
        raw_duration = request.data.get('voice_duration')
        if raw_duration is not None and str(raw_duration).strip() != '':
            try:
                voice_duration = max(0.0, float(raw_duration))
            except (TypeError, ValueError):
                voice_duration = None

        if not request.session.session_key:
            request.session.create()

        sender_id = (
            str(request.data.get('sender_id', '') or '').strip()[:128]
            or request.session.session_key
        )
        sender_name = (
            str(request.data.get('sender_name', '') or '').strip()[:60]
            or request.session.get('display_name', '')
            or 'Участник'
        )
        avatar_color = (
            str(request.data.get('avatar_color', '') or '').strip()[:20]
            or '#8b5cf6'
        )
        reply_to_id = request.data.get('reply_to_id') or request.data.get('reply_to')

        msg_dict = RoomManager.create_message(
            room=room,
            sender_id=sender_id,
            sender_name=sender_name,
            text=text,
            avatar_color=avatar_color,
            reply_to_id=reply_to_id,
            attachment=uploaded_file,
            attachment_name=uploaded_file.name,
            attachment_size=uploaded_file.size,
            attachment_mime=mime,
            attachment_type=attachment_type,
            voice_duration=voice_duration,
        )

        _broadcast_room_event(
            str(room.room_id),
            {
                'type': 'chat_message_event',
                'message': msg_dict,
            },
        )

        return Response({'message': msg_dict}, status=status.HTTP_201_CREATED)

    except Exception as e:
        logger.error(f"Failed to upload attachment to room {room_id}: {e}")
        return Response(
            {'error': 'Failed to upload attachment'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@require_room_access
def toggle_pin_message(request, room_id, message_id):
    """Toggle pin status of a message and broadcast `message_pinned` over WS."""
    try:
        room = request.room_obj
        pinned_by = (
            str((request.data or {}).get('pinned_by', '') or '').strip()[:60]
            or request.session.get('display_name', '')
            or 'Участник'
        )

        msg_dict = RoomManager.toggle_pin_message(room, message_id, pinned_by=pinned_by)
        if not msg_dict:
            return Response(
                {'error': 'Message not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        _broadcast_room_event(
            str(room.room_id),
            {
                'type': 'message_pinned_event',
                'message_id': msg_dict['id'],
                'is_pinned': msg_dict['is_pinned'],
                'pinned_by': msg_dict['pinned_by'],
            },
        )

        return Response({'message': msg_dict})

    except Exception as e:
        logger.error(f"Failed to toggle pin for message {message_id}: {e}")
        return Response(
            {'error': 'Failed to update pinned state'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@ratelimit(key='ip', rate='60/min', method='POST', block=True)
def join_room(request):
    """
    Join a room by room_id or short_code (with optional passcode & display_name).
    Allows unauthenticated guest join when `room.allow_guest_join` is True.
    """
    try:
        data = request.data or {}
        room_identifier = str(data.get('room_identifier', '') or '').strip()
        passcode = data.get('passcode')
        display_name = str(data.get('display_name', '') or '').strip()[:60]

        if not room_identifier:
            return Response(
                {'error': 'Room identifier is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_room = RoomManager.get_room(room_identifier)
        if not target_room:
            return Response(
                {'error': 'Room not found', 'code': 'NOT_FOUND'},
                status=status.HTTP_404_NOT_FOUND
            )

        settings_obj = SystemSettings.get_settings()
        is_authenticated = bool(request.session.get('authenticated', False))

        if not settings_obj.require_password and not is_authenticated:
            if not request.session.session_key:
                request.session.create()
            request.session['authenticated'] = True
            request.session['auth_timestamp'] = timezone.now().isoformat()
            is_authenticated = True

        if not is_authenticated and not target_room.allow_guest_join:
            return Response(
                {'error': 'Authentication required', 'code': 'AUTH_REQUIRED'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not request.session.session_key:
            request.session.create()

        if display_name:
            request.session['display_name'] = display_name

        participant_id = str(data.get('participant_id') or request.session.session_key)
        client_ip = get_client_ip(request)

        room, message, error_code = RoomManager.join_room(
            room_identifier=str(target_room.room_id),
            participant_id=participant_id,
            participant_ip=client_ip,
            passcode=passcode,
        )

        if not room:
            if error_code == 'PASSCODE_REQUIRED':
                return Response(
                    {'error': 'Invalid room passcode', 'code': 'PASSCODE_REQUIRED'},
                    status=status.HTTP_403_FORBIDDEN
                )
            if error_code in ('NOT_FOUND', 'EXPIRED'):
                return Response(
                    {'error': message, 'code': error_code},
                    status=status.HTTP_404_NOT_FOUND
                )
            return Response(
                {'error': message, 'code': error_code or 'JOIN_FAILED'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rid = str(room.room_id)
        guest_rooms = list(request.session.get('guest_rooms') or [])
        if rid not in guest_rooms:
            guest_rooms.append(rid)
            request.session['guest_rooms'] = guest_rooms[-50:]
        request.session.save()

        participants = RoomManager.get_participants_list(rid)
        response_data = {
            'success': True,
            'message': message,
            'room_id': rid,
            'short_code': room.short_code,
            'name': room.name,
            'room_type': room.room_type,
            'is_public': room.is_public,
            'is_permanent': room.is_permanent,
            'allow_guest_join': room.allow_guest_join,
            'has_passcode': room.has_passcode,
            'max_participants': room.max_participants,
            'participant_count': len(participants),
            'participant_id': participant_id,
            'is_guest': not bool(request.session.get('authenticated', False)),
            'expires_at': room.expires_at.isoformat() if room.expires_at else None,
        }

        logger.info(
            f"User joined room: {rid}, participant: {participant_id}, guest={response_data['is_guest']}"
        )
        return Response(response_data)

    except Exception as e:
        logger.error(f"Failed to join room: {e}")
        return Response(
            {'error': 'Failed to join room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@require_room_access
def leave_room(request, room_id):
    """Leave a room (removes live presence without deleting the room)."""
    try:
        room = request.room_obj
        participant_id = (
            (request.data or {}).get('participant_id')
            or request.session.session_key
        )
        if not participant_id:
            return Response({
                'success': True,
                'message': 'No active session found'
            })

        RoomManager.leave_room(str(room.room_id), str(participant_id))
        RoomManager.broadcast_lobby_update()
        return Response({
            'success': True,
            'message': 'Left room successfully'
        })

    except Exception as e:
        logger.error(f"Failed to leave room {room_id}: {e}")
        return Response(
            {'error': 'Failed to leave room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['DELETE'])
@permission_classes([AllowAny])
@csrf_exempt
@require_auth
def delete_room(request, room_id):
    """Explicitly delete a room."""
    try:
        room = RoomManager.get_room(room_id)
        if not room:
            return Response(
                {'error': 'Room not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        success = RoomManager.delete_room(str(room.room_id))
        if success:
            logger.info(f"Room deleted: {room.room_id}")
            return Response({
                'success': True,
                'message': 'Room deleted successfully'
            })

        return Response(
            {'error': 'Failed to delete room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    except Exception as e:
        logger.error(f"Failed to delete room {room_id}: {e}")
        return Response(
            {'error': 'Failed to delete room'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
@require_auth
def health_check(request):
    """API health check endpoint"""
    return Response({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'authenticated': True,
        'session_key': request.session.session_key
    })
