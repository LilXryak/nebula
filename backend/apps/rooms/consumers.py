# rooms/consumers.py - WebSocket consumers for multi-party WebRTC mesh signaling, group chat, and live lobby
import json
import logging
import uuid
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone

from apps.core.models import SystemSettings
from apps.rooms.models import DEFAULT_MEDIA_STATE, LOBBY_GROUP_NAME, Room, RoomManager

logger = logging.getLogger(__name__)


def _parse_bool_param(val, default=False):
    if val is None:
        return default
    lowered = str(val).strip().lower()
    if lowered in ('true', '1', 'yes', 'on'):
        return True
    if lowered in ('false', '0', 'no', 'off'):
        return False
    return default


class LobbyConsumer(AsyncWebsocketConsumer):
    """
    Lightweight WebSocket consumer at `/ws/lobby/` that notifies workspace clients
    whenever rooms are created/deleted or room voice/chat presence changes.
    """

    async def connect(self):
        await self.channel_layer.group_add(LOBBY_GROUP_NAME, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(LOBBY_GROUP_NAME, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            if data.get('type') == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': timezone.now().isoformat(),
                }))
        except Exception:
            pass

    async def rooms_updated(self, event):
        await self.send(text_data=json.dumps({
            'type': 'rooms_updated',
            'timestamp': timezone.now().isoformat(),
        }))


class VideoCallConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for handling multi-party WebRTC signaling, live presence,
    and persistent group chat with reactions, replies, pins, typing indicators, and call reactions.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.room_id = None
        self.room_group_name = None
        self.participant_id = None
        self.display_name = 'Участник'
        self.avatar_color = '#8b5cf6'
        self.in_call = True
        self.joined_room = False

    async def _notify_lobby(self):
        try:
            await self.channel_layer.group_send(
                LOBBY_GROUP_NAME,
                {'type': 'rooms_updated'},
            )
        except Exception as e:
            logger.debug(f"Lobby notify skipped: {e}")

    async def connect(self):
        """Handle WebSocket connection, access check, presence registration, and initial room_state sync."""
        try:
            raw_room_id = self.scope['url_route']['kwargs']['room_id']

            raw_qs = self.scope.get('query_string', b'').decode('utf-8', errors='ignore')
            params = parse_qs(raw_qs)

            def _qs(key, default=None):
                values = params.get(key)
                return values[0] if values else default

            has_session_middleware = 'session' in self.scope
            session = self.scope.get('session')
            session_key = getattr(session, 'session_key', None) if session is not None else None
            session_name = ''
            is_authenticated = False
            guest_rooms = []
            if session is not None:
                try:
                    session_name = session.get('display_name', '') or ''
                    is_authenticated = bool(session.get('authenticated', False))
                    guest_rooms = list(session.get('guest_rooms') or [])
                except Exception:
                    session_name = ''

            # Resolve room
            room_info = await self._load_room_for_connect(raw_room_id)
            if not room_info:
                await self.close(code=4004)  # Room not found or expired
                return

            self.room_id = room_info['room_id']
            self.room_group_name = f'room_{self.room_id}'

            # Access check when SessionMiddleware is active
            if has_session_middleware:
                require_password = await self._get_require_password()
                guest_allowed = (
                    (self.room_id in guest_rooms)
                    or (room_info['allow_guest_join'] and not room_info['has_passcode'])
                )
                if require_password and not is_authenticated and not guest_allowed:
                    await self.close(code=4001)  # Unauthorized
                    return

            # Identity fields from query string with session/random fallback
            self.participant_id = (
                (_qs('pid') or '').strip()[:128]
                or session_key
                or f'p_{uuid.uuid4().hex[:12]}'
            )
            self.display_name = (
                (_qs('name') or '').strip()[:60]
                or session_name.strip()[:60]
                or 'Участник'
            )
            self.avatar_color = (_qs('color') or '#8b5cf6').strip()[:20] or '#8b5cf6'
            default_in_call = room_info['room_type'] in (
                Room.ROOM_TYPE_VIDEO,
                Room.ROOM_TYPE_VOICE,
            )
            self.in_call = _parse_bool_param(_qs('in_call'), default=default_in_call)

            # Check room capacity before joining
            presence = await self._get_presence(self.room_id)
            max_participants = room_info['max_participants']
            if (
                len(presence) >= max_participants
                and self.participant_id not in presence
            ):
                await self.close(code=4003)  # Room is full
                return

            # Add participant to live presence
            participant_obj = await self._upsert_participant(
                room_id=self.room_id,
                participant_id=self.participant_id,
                display_name=self.display_name,
                avatar_color=self.avatar_color,
                media_state=dict(DEFAULT_MEDIA_STATE),
                in_call=self.in_call,
            )

            # Join channel group and accept socket
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name,
            )
            await self.accept()
            self.joined_room = True

            # Send initial room_state to the connecting client
            participants_list, recent_messages, pinned_messages = await self._load_initial_state(
                self.room_id
            )
            await self.send(text_data=json.dumps({
                'type': 'room_state',
                'self_id': self.participant_id,
                'room': room_info,
                'participants': participants_list,
                'messages': recent_messages,
                'pinned_messages': pinned_messages,
            }))

            # Notify other participants about new user
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_joined',
                    'participant_id': self.participant_id,
                    'participant': participant_obj,
                    'timestamp': timezone.now().isoformat(),
                }
            )

            await self._notify_lobby()

            logger.info(
                f"User {self.participant_id} ({self.display_name}) connected to room {self.room_id}"
            )

        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            await self.close(code=4000)

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection and remove live presence."""
        try:
            if self.joined_room and self.room_group_name and self.participant_id:
                await self._remove_participant(self.room_id, self.participant_id)

                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'user_left',
                        'participant_id': self.participant_id,
                        'display_name': self.display_name,
                        'timestamp': timezone.now().isoformat(),
                    }
                )

                await self.channel_layer.group_discard(
                    self.room_group_name,
                    self.channel_name,
                )

                await self._notify_lobby()

                logger.info(
                    f"User {self.participant_id} disconnected from room {self.room_id} (code={close_code})"
                )

        except Exception as e:
            logger.error(f"WebSocket disconnect error: {e}")

    async def receive(self, text_data):
        """Route incoming WebSocket JSON messages."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')

            if not message_type:
                await self.send_error('Message type is required')
                return

            if message_type == 'offer':
                await self.handle_webrtc_offer(data)
            elif message_type == 'answer':
                await self.handle_webrtc_answer(data)
            elif message_type == 'ice_candidate':
                await self.handle_ice_candidate(data)
            elif message_type == 'media_state':
                await self.handle_media_state(data)
            elif message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'chat_reaction':
                await self.handle_chat_reaction(data)
            elif message_type == 'pin_message':
                await self.handle_pin_message(data)
            elif message_type == 'typing':
                await self.handle_typing(data)
            elif message_type == 'call_reaction':
                await self.handle_call_reaction(data)
            elif message_type == 'update_profile':
                await self.handle_update_profile(data)
            elif message_type == 'ping':
                await self.handle_ping()
            else:
                await self.send_error(f'Unknown message type: {message_type}')

        except json.JSONDecodeError:
            await self.send_error('Invalid JSON format')
        except Exception as e:
            logger.error(f"WebSocket receive error: {e}")
            await self.send_error('Message processing failed')

    # --- Incoming handlers ---

    async def handle_webrtc_offer(self, data):
        target = data.get('target')
        offer = data.get('offer')
        if not target or not offer:
            await self.send_error('Both target and offer are required')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'webrtc_offer',
                'offer': offer,
                'sender': self.participant_id,
                'target': target,
                'timestamp': timezone.now().isoformat(),
            }
        )

    async def handle_webrtc_answer(self, data):
        target = data.get('target')
        answer = data.get('answer')
        if not target or not answer:
            await self.send_error('Both target and answer are required')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'webrtc_answer',
                'answer': answer,
                'sender': self.participant_id,
                'target': target,
                'timestamp': timezone.now().isoformat(),
            }
        )

    async def handle_ice_candidate(self, data):
        target = data.get('target')
        candidate = data.get('candidate')
        if not target or not candidate:
            await self.send_error('Both target and candidate are required')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'ice_candidate',
                'candidate': candidate,
                'sender': self.participant_id,
                'target': target,
                'timestamp': timezone.now().isoformat(),
            }
        )

    async def handle_media_state(self, data):
        media_state = data.get('state')
        if not isinstance(media_state, dict):
            media_state = {}

        in_call = data.get('in_call')
        if in_call is not None:
            in_call = bool(in_call)
            self.in_call = in_call

        updated = await self._update_participant_media(
            self.room_id,
            self.participant_id,
            media_state=media_state,
            in_call=in_call,
        )

        final_state = updated['media_state'] if updated else media_state
        final_in_call = updated['in_call'] if updated else self.in_call

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'media_state_update',
                'participant_id': self.participant_id,
                'state': final_state,
                'in_call': final_in_call,
                'timestamp': timezone.now().isoformat(),
            }
        )

        await self._notify_lobby()

    async def handle_chat_message(self, data):
        raw_text = data.get('text')
        if raw_text is None:
            await self.send_error('Message text is required')
            return

        text = str(raw_text).strip()
        if not text:
            await self.send_error('Message text cannot be empty')
            return
        if len(text) > 4000:
            await self.send_error('Message text exceeds maximum length of 4000 characters')
            return

        reply_to_id = data.get('reply_to_id') or data.get('reply_to')
        msg_dict = await self._save_chat_message(
            room_id=self.room_id,
            sender_id=self.participant_id,
            sender_name=self.display_name,
            avatar_color=self.avatar_color,
            text=text,
            reply_to_id=reply_to_id,
        )
        if not msg_dict:
            await self.send_error('Room is no longer available')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message_event',
                'message': msg_dict,
            }
        )

    async def handle_chat_reaction(self, data):
        message_id = data.get('message_id')
        emoji = str(data.get('emoji', '') or '').strip()[:16]
        if not message_id or not emoji:
            await self.send_error('message_id and emoji are required')
            return

        updated_id, reactions = await self._toggle_chat_reaction(
            room_id=self.room_id,
            message_id=message_id,
            participant_id=self.participant_id,
            emoji=emoji,
        )
        if not updated_id:
            await self.send_error('Message not found')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_reaction_update',
                'message_id': updated_id,
                'reactions': reactions,
            }
        )

    async def handle_pin_message(self, data):
        message_id = data.get('message_id')
        if not message_id:
            await self.send_error('message_id is required')
            return

        msg_dict = await self._toggle_pin_message(
            room_id=self.room_id,
            message_id=message_id,
            pinned_by=self.display_name,
        )
        if not msg_dict:
            await self.send_error('Message not found')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'message_pinned_event',
                'message_id': msg_dict['id'],
                'is_pinned': msg_dict['is_pinned'],
                'pinned_by': msg_dict['pinned_by'],
            }
        )

    async def handle_typing(self, data):
        is_typing = bool(data.get('is_typing', False))
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_event',
                'participant_id': self.participant_id,
                'display_name': self.display_name,
                'is_typing': is_typing,
            }
        )

    async def handle_call_reaction(self, data):
        emoji = str(data.get('emoji', '') or '').strip()[:16]
        if not emoji:
            await self.send_error('Emoji is required')
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'call_reaction_event',
                'participant_id': self.participant_id,
                'display_name': self.display_name,
                'emoji': emoji,
                'timestamp': timezone.now().isoformat(),
            }
        )

    async def handle_update_profile(self, data):
        new_name = data.get('display_name')
        new_color = data.get('avatar_color')

        if new_name is not None:
            cleaned = str(new_name).strip()[:60]
            if cleaned:
                self.display_name = cleaned

        if new_color is not None:
            cleaned_color = str(new_color).strip()[:20]
            if cleaned_color:
                self.avatar_color = cleaned_color

        await self._update_participant_profile(
            self.room_id,
            self.participant_id,
            display_name=self.display_name,
            avatar_color=self.avatar_color,
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'participant_updated',
                'participant_id': self.participant_id,
                'display_name': self.display_name,
                'avatar_color': self.avatar_color,
            }
        )

        await self._notify_lobby()

    async def handle_ping(self):
        await self.send(text_data=json.dumps({
            'type': 'pong',
            'timestamp': timezone.now().isoformat(),
        }))

    # --- Group event dispatchers ---

    async def user_joined(self, event):
        if event['participant_id'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'user_joined',
                'participant_id': event['participant_id'],
                'participant': event['participant'],
                'timestamp': event['timestamp'],
            }))

    async def user_left(self, event):
        if event['participant_id'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'user_left',
                'participant_id': event['participant_id'],
                'display_name': event.get('display_name', ''),
                'timestamp': event['timestamp'],
            }))

    async def webrtc_offer(self, event):
        if event.get('target') == self.participant_id and event['sender'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'webrtc_offer',
                'offer': event['offer'],
                'sender': event['sender'],
                'timestamp': event['timestamp'],
            }))

    async def webrtc_answer(self, event):
        if event.get('target') == self.participant_id and event['sender'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'webrtc_answer',
                'answer': event['answer'],
                'sender': event['sender'],
                'timestamp': event['timestamp'],
            }))

    async def ice_candidate(self, event):
        if event.get('target') == self.participant_id and event['sender'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'ice_candidate',
                'candidate': event['candidate'],
                'sender': event['sender'],
                'timestamp': event['timestamp'],
            }))

    async def media_state_update(self, event):
        if event['participant_id'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'media_state_update',
                'participant_id': event['participant_id'],
                'state': event['state'],
                'in_call': event.get('in_call', False),
                'timestamp': event['timestamp'],
            }))

    async def chat_message_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message'],
        }))

    async def chat_reaction_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_reaction_update',
            'message_id': event['message_id'],
            'reactions': event['reactions'],
        }))

    async def message_pinned_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message_pinned',
            'message_id': event['message_id'],
            'is_pinned': event['is_pinned'],
            'pinned_by': event['pinned_by'],
        }))

    async def typing_event(self, event):
        if event['participant_id'] != self.participant_id:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'participant_id': event['participant_id'],
                'display_name': event['display_name'],
                'is_typing': event['is_typing'],
            }))

    async def call_reaction_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'call_reaction',
            'participant_id': event['participant_id'],
            'display_name': event['display_name'],
            'emoji': event['emoji'],
            'timestamp': event['timestamp'],
        }))

    async def participant_updated(self, event):
        await self.send(text_data=json.dumps({
            'type': 'participant_updated',
            'participant_id': event['participant_id'],
            'display_name': event['display_name'],
            'avatar_color': event['avatar_color'],
        }))

    # --- Helpers & DB sync bridges ---

    async def send_error(self, error_message):
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': error_message,
            'timestamp': timezone.now().isoformat(),
        }))

    @database_sync_to_async
    def _get_require_password(self):
        return SystemSettings.get_settings().require_password

    @database_sync_to_async
    def _load_room_for_connect(self, identifier):
        room = RoomManager.get_room(identifier)
        if not room:
            return None
        return {
            'room_id': str(room.room_id),
            'short_code': room.short_code,
            'name': room.name,
            'room_type': room.room_type,
            'max_participants': room.max_participants,
            'is_public': room.is_public,
            'is_permanent': room.is_permanent,
            'allow_guest_join': room.allow_guest_join,
            'has_passcode': room.has_passcode,
            'created_at': room.created_at.isoformat(),
            'expires_at': room.expires_at.isoformat() if room.expires_at else None,
        }

    @database_sync_to_async
    def _get_presence(self, room_id):
        return RoomManager.get_presence(room_id)

    @database_sync_to_async
    def _upsert_participant(self, **kwargs):
        return RoomManager.upsert_participant(**kwargs)

    @database_sync_to_async
    def _update_participant_media(self, room_id, participant_id, media_state=None, in_call=None):
        return RoomManager.update_participant_media(
            room_id, participant_id, media_state=media_state, in_call=in_call
        )

    @database_sync_to_async
    def _update_participant_profile(self, room_id, participant_id, display_name=None, avatar_color=None):
        return RoomManager.update_participant_profile(
            room_id, participant_id, display_name=display_name, avatar_color=avatar_color
        )

    @database_sync_to_async
    def _remove_participant(self, room_id, participant_id):
        return RoomManager.leave_room(room_id, participant_id)

    @database_sync_to_async
    def _load_initial_state(self, room_id):
        participants = RoomManager.get_participants_list(room_id)
        room = RoomManager.get_room_by_id(room_id)
        messages = RoomManager.get_recent_messages(room, limit=100) if room else []
        pinned = RoomManager.get_pinned_messages(room) if room else []
        return participants, messages, pinned

    @database_sync_to_async
    def _save_chat_message(self, room_id, sender_id, sender_name, avatar_color, text, reply_to_id=None):
        room = RoomManager.get_room_by_id(room_id)
        if not room:
            return None
        return RoomManager.create_message(
            room=room,
            sender_id=sender_id,
            sender_name=sender_name,
            avatar_color=avatar_color,
            text=text,
            reply_to_id=reply_to_id,
        )

    @database_sync_to_async
    def _toggle_chat_reaction(self, room_id, message_id, participant_id, emoji):
        room = RoomManager.get_room_by_id(room_id)
        if not room:
            return None, None
        return RoomManager.toggle_reaction(room, message_id, participant_id, emoji)

    @database_sync_to_async
    def _toggle_pin_message(self, room_id, message_id, pinned_by=''):
        room = RoomManager.get_room_by_id(room_id)
        if not room:
            return None
        return RoomManager.toggle_pin_message(room, message_id, pinned_by=pinned_by)
