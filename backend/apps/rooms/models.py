# rooms/models.py - Room & RoomMessage models and RoomManager
import logging
import os
import secrets
import string
import uuid
from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.core.cache import cache
from django.db import models
from django.db.models import Q
from django.utils import timezone

logger = logging.getLogger(__name__)

LOBBY_GROUP_NAME = 'nebula_lobby'

DEFAULT_MEDIA_STATE = {
    'audio': False,
    'video': False,
    'screen': False,
    'handRaised': False,
}


class Room(models.Model):
    """
    Persistent room model supporting permanent workspace channels (chat/voice)
    and temporary guest rooms (video/voice/chat).
    """
    ROOM_TYPE_CHAT = 'chat'
    ROOM_TYPE_VOICE = 'voice'
    ROOM_TYPE_VIDEO = 'video'
    ROOM_TYPE_CHOICES = [
        (ROOM_TYPE_CHAT, 'Group Chat'),
        (ROOM_TYPE_VOICE, 'Voice Channel'),
        (ROOM_TYPE_VIDEO, 'Video Call'),
    ]

    room_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    short_code = models.CharField(max_length=16, unique=True, db_index=True)
    name = models.CharField(max_length=120, default='', blank=True)
    room_type = models.CharField(
        max_length=10,
        choices=ROOM_TYPE_CHOICES,
        default=ROOM_TYPE_VIDEO,
    )
    max_participants = models.PositiveIntegerField(default=12)
    is_public = models.BooleanField(default=False, db_index=True)
    is_permanent = models.BooleanField(default=False, db_index=True)
    allow_guest_join = models.BooleanField(default=True)
    passcode_hash = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    creator_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_public', 'is_active', 'expires_at']),
            models.Index(fields=['is_permanent', 'is_active']),
        ]

    def set_passcode(self, raw_passcode):
        if raw_passcode:
            self.passcode_hash = make_password(str(raw_passcode))
        else:
            self.passcode_hash = ''

    def check_passcode(self, raw_passcode):
        if not self.passcode_hash:
            return True
        if not raw_passcode:
            return False
        return check_password(str(raw_passcode), self.passcode_hash)

    @property
    def has_passcode(self):
        return bool(self.passcode_hash)

    @property
    def is_expired(self):
        if self.is_permanent or self.expires_at is None:
            return False
        return timezone.now() > self.expires_at

    def to_summary_dict(self, participants=None, last_message=None):
        participants_list = list(participants) if participants is not None else []
        return {
            'room_id': str(self.room_id),
            'short_code': self.short_code,
            'name': self.name,
            'room_type': self.room_type,
            'max_participants': self.max_participants,
            'participant_count': len(participants_list),
            'participants': participants_list,
            'has_passcode': self.has_passcode,
            'is_public': self.is_public,
            'is_permanent': self.is_permanent,
            'allow_guest_join': self.allow_guest_join,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'last_message': last_message,
        }

    def __str__(self):
        label = self.name or self.short_code
        kind = 'perm' if self.is_permanent else 'temp'
        return f"{label} ({self.room_type}, {kind}, {self.short_code})"


class RoomMessage(models.Model):
    """Persistent group chat message with optional attachment, voice note, reply, pin, and reactions."""
    ATTACHMENT_NONE = 'none'
    ATTACHMENT_IMAGE = 'image'
    ATTACHMENT_FILE = 'file'
    ATTACHMENT_VOICE = 'voice'
    ATTACHMENT_TYPE_CHOICES = [
        (ATTACHMENT_NONE, 'None'),
        (ATTACHMENT_IMAGE, 'Image'),
        (ATTACHMENT_FILE, 'File'),
        (ATTACHMENT_VOICE, 'Voice'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='messages')
    sender_id = models.CharField(max_length=128)
    sender_name = models.CharField(max_length=120)
    avatar_color = models.CharField(max_length=20, default='#8b5cf6')
    text = models.TextField(blank=True, default='')
    reply_to = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='replies',
    )
    reactions = models.JSONField(default=dict, blank=True)
    is_system = models.BooleanField(default=False)

    # Phase 2: attachments, voice messages, and pins
    attachment = models.FileField(upload_to='room_attachments/%Y/%m/', null=True, blank=True)
    attachment_name = models.CharField(max_length=255, blank=True, default='')
    attachment_size = models.PositiveIntegerField(default=0)
    attachment_mime = models.CharField(max_length=120, blank=True, default='')
    attachment_type = models.CharField(
        max_length=20,
        choices=ATTACHMENT_TYPE_CHOICES,
        default=ATTACHMENT_NONE,
    )
    voice_duration = models.FloatField(null=True, blank=True)
    is_pinned = models.BooleanField(default=False, db_index=True)
    pinned_by = models.CharField(max_length=120, blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['room', 'created_at']),
            models.Index(fields=['room', 'is_pinned']),
        ]

    def _preview_text(self):
        if self.text:
            return self.text[:200]
        if self.attachment_type == self.ATTACHMENT_IMAGE:
            return 'Изображение'
        if self.attachment_type == self.ATTACHMENT_VOICE:
            return 'Голосовое сообщение'
        if self.attachment_name:
            return f'Файл: {self.attachment_name}'
        return ''

    def to_dict(self):
        reply_data = None
        if self.reply_to_id and self.reply_to:
            reply_data = {
                'id': str(self.reply_to.id),
                'sender_name': self.reply_to.sender_name,
                'text': self.reply_to._preview_text(),
            }

        attachment_data = None
        if self.attachment and self.attachment.name:
            attachment_data = {
                'url': self.attachment.url,
                'name': self.attachment_name or os.path.basename(self.attachment.name),
                'size': self.attachment_size,
                'mime': self.attachment_mime,
                'type': (
                    self.attachment_type
                    if self.attachment_type != self.ATTACHMENT_NONE
                    else self.ATTACHMENT_FILE
                ),
                'duration': self.voice_duration,
            }

        return {
            'id': str(self.id),
            'sender_id': self.sender_id,
            'sender_name': self.sender_name,
            'avatar_color': self.avatar_color,
            'text': self.text,
            'reply_to': reply_data,
            'reactions': self.reactions if isinstance(self.reactions, dict) else {},
            'is_system': self.is_system,
            'is_pinned': self.is_pinned,
            'pinned_by': self.pinned_by,
            'attachment': attachment_data,
            'created_at': self.created_at.isoformat(),
        }

    def __str__(self):
        return f"[{self.room.short_code}] {self.sender_name}: {self._preview_text()[:40]}"


class RoomManager:
    """
    Manager class for room operations backed by Django ORM (`Room`, `RoomMessage`)
    and cache-based live presence (`room_presence_<room_id>`).
    Permanent rooms never expire; temporary rooms persist until `expires_at`.
    """

    @staticmethod
    def _presence_key(room_id):
        return f'room_presence_{room_id}'

    @classmethod
    def get_presence(cls, room_id):
        """Return dict {participant_id: participant_info} for live room presence."""
        data = cache.get(cls._presence_key(room_id))
        return dict(data) if isinstance(data, dict) else {}

    @classmethod
    def _save_presence(cls, room_id, presence_dict):
        timeout = max(getattr(settings, 'ROOM_EXPIRY_HOURS', 24) * 3600, 3600)
        cache.set(cls._presence_key(room_id), presence_dict, timeout=timeout)

    @classmethod
    def get_participants_list(cls, room_id):
        return list(cls.get_presence(room_id).values())

    @classmethod
    def broadcast_lobby_update(cls):
        """Notify connected `/ws/lobby/` clients that rooms or presence changed."""
        try:
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    LOBBY_GROUP_NAME,
                    {'type': 'rooms_updated'},
                )
        except Exception as e:
            logger.debug(f"Lobby broadcast skipped: {e}")

    @classmethod
    def upsert_participant(
        cls,
        room_id,
        participant_id,
        display_name='Участник',
        avatar_color='#8b5cf6',
        media_state=None,
        in_call=False,
    ):
        presence = cls.get_presence(room_id)
        existing = presence.get(participant_id)
        merged_media = dict(DEFAULT_MEDIA_STATE)
        if existing and isinstance(existing.get('media_state'), dict):
            merged_media.update(existing['media_state'])
        if isinstance(media_state, dict):
            merged_media.update(media_state)

        participant = {
            'participant_id': participant_id,
            'display_name': (display_name or 'Участник').strip()[:60] or 'Участник',
            'avatar_color': (avatar_color or '#8b5cf6')[:20],
            'media_state': merged_media,
            'in_call': bool(in_call),
            'joined_at': (
                existing['joined_at']
                if existing and existing.get('joined_at')
                else timezone.now().isoformat()
            ),
        }
        presence[participant_id] = participant
        cls._save_presence(room_id, presence)
        return participant

    @classmethod
    def update_participant_media(cls, room_id, participant_id, media_state=None, in_call=None):
        presence = cls.get_presence(room_id)
        participant = presence.get(participant_id)
        if not participant:
            return None

        if isinstance(media_state, dict):
            current_state = dict(DEFAULT_MEDIA_STATE)
            current_state.update(participant.get('media_state') or {})
            current_state.update(media_state)
            participant['media_state'] = current_state

        if in_call is not None:
            participant['in_call'] = bool(in_call)

        presence[participant_id] = participant
        cls._save_presence(room_id, presence)
        return participant

    @classmethod
    def update_participant_profile(cls, room_id, participant_id, display_name=None, avatar_color=None):
        presence = cls.get_presence(room_id)
        participant = presence.get(participant_id)
        if not participant:
            return None

        if display_name is not None:
            cleaned = str(display_name).strip()[:60]
            if cleaned:
                participant['display_name'] = cleaned

        if avatar_color is not None:
            cleaned_color = str(avatar_color).strip()[:20]
            if cleaned_color:
                participant['avatar_color'] = cleaned_color

        presence[participant_id] = participant
        cls._save_presence(room_id, presence)
        return participant

    @classmethod
    def remove_participant(cls, room_id, participant_id):
        presence = cls.get_presence(room_id)
        removed = presence.pop(participant_id, None)
        if removed is not None:
            cls._save_presence(room_id, presence)
        return removed

    @classmethod
    def generate_short_code(cls, length=None):
        """Generate a unique short code for room access."""
        length = length or getattr(settings, 'SHORT_CODE_LENGTH', 6)
        characters = string.ascii_uppercase + string.digits
        max_attempts = 100

        for _ in range(max_attempts):
            code = ''.join(secrets.choice(characters) for _ in range(length))
            if not Room.objects.filter(short_code=code).exists():
                return code

        raise ValueError("Unable to generate unique short code")

    @classmethod
    def ensure_default_permanent_rooms(cls):
        """Auto-seed 2 default permanent workspace channels if none exist yet."""
        if Room.objects.filter(is_permanent=True, is_active=True).exists():
            return

        from apps.core.models import SystemSettings
        sys_settings = SystemSettings.get_settings()
        default_limit = max(2, min(30, int(sys_settings.default_max_participants or 12)))

        Room.objects.create(
            short_code=cls.generate_short_code(),
            name='Общий чат',
            room_type=Room.ROOM_TYPE_CHAT,
            max_participants=30,
            is_public=True,
            is_permanent=True,
            allow_guest_join=False,
            is_active=True,
            expires_at=None,
        )
        Room.objects.create(
            short_code=cls.generate_short_code(),
            name='Голосовая комната',
            room_type=Room.ROOM_TYPE_VOICE,
            max_participants=default_limit,
            is_public=True,
            is_permanent=True,
            allow_guest_join=False,
            is_active=True,
            expires_at=None,
        )

    @classmethod
    def create_room(
        cls,
        creator_ip=None,
        name='',
        room_type='video',
        max_participants=None,
        is_public=False,
        is_permanent=False,
        allow_guest_join=None,
        passcode=None,
    ):
        """Create a new persistent room (permanent channel or temporary room)."""
        from apps.core.models import RoomActivityLog, SystemSettings

        sys_settings = SystemSettings.get_settings()

        valid_types = (Room.ROOM_TYPE_CHAT, Room.ROOM_TYPE_VOICE, Room.ROOM_TYPE_VIDEO)
        if room_type not in valid_types:
            room_type = Room.ROOM_TYPE_VIDEO

        if max_participants is None:
            max_participants = sys_settings.default_max_participants or getattr(
                settings, 'MAX_PARTICIPANTS_PER_ROOM', 12
            )
        max_participants = max(2, min(30, int(max_participants)))

        is_permanent = bool(is_permanent)
        if allow_guest_join is None:
            allow_guest_join = not is_permanent
        else:
            allow_guest_join = bool(allow_guest_join)

        if is_permanent:
            expires_at = None
        else:
            expiry_hours = sys_settings.room_expiry_hours or getattr(settings, 'ROOM_EXPIRY_HOURS', 24)
            expires_at = timezone.now() + timedelta(hours=expiry_hours)
            if is_public and not sys_settings.allow_public_rooms:
                is_public = False

        room = Room(
            short_code=cls.generate_short_code(),
            name=(name or '').strip()[:120],
            room_type=room_type,
            max_participants=max_participants,
            is_public=bool(is_public),
            is_permanent=is_permanent,
            allow_guest_join=allow_guest_join,
            is_active=True,
            expires_at=expires_at,
            creator_ip=creator_ip,
        )
        if passcode:
            room.set_passcode(str(passcode).strip())
        room.save()

        RoomActivityLog.objects.create(
            room_id=str(room.room_id),
            action='created',
            ip_address=creator_ip,
        )

        cls.broadcast_lobby_update()
        return room

    @classmethod
    def _expire_if_needed(cls, room):
        if room and room.is_expired:
            room.is_active = False
            room.save(update_fields=['is_active'])
            cache.delete(cls._presence_key(str(room.room_id)))
            from apps.core.models import RoomActivityLog
            RoomActivityLog.objects.create(
                room_id=str(room.room_id),
                action='expired',
            )
            return None
        return room

    @classmethod
    def get_room_by_id(cls, room_id):
        """Retrieve active, non-expired room by UUID."""
        try:
            uid = uuid.UUID(str(room_id))
        except (ValueError, TypeError, AttributeError):
            return None

        room = Room.objects.filter(room_id=uid, is_active=True).first()
        return cls._expire_if_needed(room)

    @classmethod
    def get_room_by_code(cls, short_code):
        """Retrieve active, non-expired room by short code (case-insensitive)."""
        if not short_code:
            return None
        code = str(short_code).strip()
        if not code:
            return None
        room = Room.objects.filter(short_code__iexact=code, is_active=True).first()
        return cls._expire_if_needed(room)

    @classmethod
    def get_room(cls, identifier):
        """Lookup active room by UUID first, then by short_code."""
        room = cls.get_room_by_id(identifier)
        if room is None:
            room = cls.get_room_by_code(identifier)
        return room

    @classmethod
    def _serialize_room_for_list(cls, room):
        participants = cls.get_participants_list(str(room.room_id))
        last_msg = room.messages.order_by('-created_at').first()
        last_msg_dict = None
        if last_msg:
            last_msg_dict = {
                'id': str(last_msg.id),
                'sender_name': last_msg.sender_name,
                'text': last_msg._preview_text(),
                'is_system': last_msg.is_system,
                'attachment_type': last_msg.attachment_type,
                'created_at': last_msg.created_at.isoformat(),
            }
        return room.to_summary_dict(
            participants=participants,
            last_message=last_msg_dict,
        )

    @classmethod
    def list_public_rooms_grouped(cls):
        """
        Return grouped workspace rooms (auto-seeding default permanent channels on first call).
        Includes live `participants` array for every room.
        """
        cls.ensure_default_permanent_rooms()
        now = timezone.now()

        permanent_qs = Room.objects.filter(
            is_permanent=True,
            is_active=True,
        ).order_by('created_at')

        temporary_qs = Room.objects.filter(
            is_permanent=False,
            is_public=True,
            is_active=True,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=now)
        ).order_by('-created_at')

        permanent_chats = []
        permanent_voices = []
        for room in permanent_qs:
            serialized = cls._serialize_room_for_list(room)
            if room.room_type == Room.ROOM_TYPE_CHAT:
                permanent_chats.append(serialized)
            else:
                permanent_voices.append(serialized)

        temporary_rooms = [cls._serialize_room_for_list(r) for r in temporary_qs]
        all_rooms = permanent_chats + permanent_voices + temporary_rooms

        return {
            'rooms': all_rooms,
            'permanent_chats': permanent_chats,
            'permanent_voices': permanent_voices,
            'temporary_rooms': temporary_rooms,
            'count': len(all_rooms),
        }

    @classmethod
    def list_public_rooms(cls):
        """Backwards-compatible flat list of public & permanent rooms."""
        return cls.list_public_rooms_grouped()['rooms']

    @classmethod
    def join_room(cls, room_identifier, participant_id, participant_ip=None, passcode=None):
        """
        Validate room access and capacity for a participant.
        Returns tuple: (room, message, error_code) where error_code is None on success.
        """
        room = cls.get_room_by_id(room_identifier)
        if room is None:
            room = cls.get_room_by_code(room_identifier)

        if not room:
            return None, "Room not found", "NOT_FOUND"

        if not room.is_active:
            return None, "Room is not active", "INACTIVE"

        if room.is_expired:
            cls._expire_if_needed(room)
            return None, "Room has expired", "EXPIRED"

        if room.has_passcode and not room.check_passcode(passcode):
            return None, "Invalid room passcode", "PASSCODE_REQUIRED"

        presence = cls.get_presence(str(room.room_id))
        if participant_id not in presence and len(presence) >= room.max_participants:
            return None, "Room is full", "ROOM_FULL"

        from apps.core.models import RoomActivityLog
        RoomActivityLog.objects.create(
            room_id=str(room.room_id),
            action='joined',
            participant_count=len(presence),
            ip_address=participant_ip,
        )

        return room, "Successfully joined room", None

    @classmethod
    def leave_room(cls, room_id, participant_id):
        """Remove participant from live presence without deleting the room."""
        removed = cls.remove_participant(str(room_id), participant_id)
        if removed is not None:
            presence = cls.get_presence(str(room_id))
            from apps.core.models import RoomActivityLog
            RoomActivityLog.objects.create(
                room_id=str(room_id),
                action='left',
                participant_count=len(presence),
            )
            return True
        return False

    @classmethod
    def delete_room(cls, room_id):
        """Explicitly delete a room and clear its live presence."""
        room = cls.get_room(room_id)
        if not room:
            return False

        rid = str(room.room_id)
        cache.delete(cls._presence_key(rid))
        room.delete()

        from apps.core.models import RoomActivityLog
        RoomActivityLog.objects.create(
            room_id=rid,
            action='deleted',
        )
        cls.broadcast_lobby_update()
        return True

    @classmethod
    def get_recent_messages(cls, room, limit=100, query=None, pinned_only=False):
        """
        Return up to `limit` latest messages ordered by `created_at` ASC.
        Supports optional text/attachment_name search (`query`) and `pinned_only` filter.
        """
        limit = max(1, min(200, int(limit)))
        qs = RoomMessage.objects.filter(room=room).select_related('reply_to')

        if pinned_only:
            qs = qs.filter(is_pinned=True)

        if query:
            q_clean = str(query).strip()
            if q_clean:
                qs = qs.filter(
                    Q(text__icontains=q_clean) | Q(attachment_name__icontains=q_clean)
                )

        messages_list = list(qs.order_by('-created_at')[:limit])
        messages_list.reverse()
        return [m.to_dict() for m in messages_list]

    @classmethod
    def get_pinned_messages(cls, room):
        qs = (
            RoomMessage.objects.filter(room=room, is_pinned=True)
            .select_related('reply_to')
            .order_by('created_at')
        )
        return [m.to_dict() for m in qs]

    @classmethod
    def create_message(
        cls,
        room,
        sender_id,
        sender_name,
        text='',
        avatar_color='#8b5cf6',
        reply_to_id=None,
        is_system=False,
        attachment=None,
        attachment_name='',
        attachment_size=0,
        attachment_mime='',
        attachment_type=RoomMessage.ATTACHMENT_NONE,
        voice_duration=None,
    ):
        reply_obj = None
        if reply_to_id:
            try:
                reply_uuid = uuid.UUID(str(reply_to_id))
                reply_obj = RoomMessage.objects.filter(id=reply_uuid, room=room).first()
            except (ValueError, TypeError):
                reply_obj = None

        msg = RoomMessage.objects.create(
            room=room,
            sender_id=str(sender_id)[:128],
            sender_name=(sender_name or 'Участник').strip()[:120] or 'Участник',
            avatar_color=(avatar_color or '#8b5cf6')[:20],
            text=text or '',
            reply_to=reply_obj,
            reactions={},
            is_system=bool(is_system),
            attachment=attachment,
            attachment_name=(attachment_name or '')[:255],
            attachment_size=int(attachment_size or 0),
            attachment_mime=(attachment_mime or '')[:120],
            attachment_type=attachment_type or RoomMessage.ATTACHMENT_NONE,
            voice_duration=voice_duration,
        )
        return msg.to_dict()

    @classmethod
    def toggle_pin_message(cls, room, message_id, pinned_by=''):
        try:
            msg_uuid = uuid.UUID(str(message_id))
        except (ValueError, TypeError):
            return None

        msg = RoomMessage.objects.filter(id=msg_uuid, room=room).select_related('reply_to').first()
        if not msg:
            return None

        msg.is_pinned = not msg.is_pinned
        msg.pinned_by = (str(pinned_by).strip()[:120] if msg.is_pinned else '')
        msg.save(update_fields=['is_pinned', 'pinned_by'])
        return msg.to_dict()

    @classmethod
    def toggle_reaction(cls, room, message_id, participant_id, emoji):
        try:
            msg_uuid = uuid.UUID(str(message_id))
        except (ValueError, TypeError):
            return None, None

        msg = RoomMessage.objects.filter(id=msg_uuid, room=room).first()
        if not msg:
            return None, None

        reactions = dict(msg.reactions) if isinstance(msg.reactions, dict) else {}
        users = list(reactions.get(emoji, []))
        pid = str(participant_id)
        if pid in users:
            users.remove(pid)
        else:
            users.append(pid)

        if users:
            reactions[emoji] = users
        else:
            reactions.pop(emoji, None)

        msg.reactions = reactions
        msg.save(update_fields=['reactions'])
        return str(msg.id), reactions

    @classmethod
    def cleanup_expired_rooms(cls):
        """Deactivate all expired temporary rooms and clear their presence."""
        expired_rooms = Room.objects.filter(
            is_permanent=False,
            is_active=True,
            expires_at__lte=timezone.now(),
        )
        count = 0
        for room in expired_rooms:
            cls._expire_if_needed(room)
            count += 1
        return count
