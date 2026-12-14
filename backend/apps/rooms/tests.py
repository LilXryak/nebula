import tempfile

from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from apps.core.models import SystemSettings
from apps.rooms.models import Room, RoomManager, RoomMessage
from apps.rooms.routing import websocket_urlpatterns


@override_settings(RATELIMIT_ENABLE=False)
class RoomApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.client.post('/api/auth/login/', {'password': 'admin123', 'display_name': 'Tester'}, format='json')

    def test_default_permanent_rooms_auto_created_and_grouped(self):
        resp = self.client.get('/api/rooms/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data['permanent_chats']), 1)
        self.assertEqual(len(data['permanent_voices']), 1)
        self.assertEqual(data['permanent_chats'][0]['name'], 'Общий чат')
        self.assertTrue(data['permanent_chats'][0]['is_permanent'])
        self.assertFalse(data['permanent_chats'][0]['allow_guest_join'])
        self.assertIsNone(data['permanent_chats'][0]['expires_at'])
        self.assertEqual(data['permanent_voices'][0]['name'], 'Голосовая комната')
        self.assertEqual(data['permanent_voices'][0]['room_type'], 'voice')
        self.assertIn('participants', data['permanent_voices'][0])

    def test_create_list_join_passcode_messages_and_delete(self):
        # Create public temporary video room with passcode
        resp = self.client.post(
            '/api/rooms/create/',
            {
                'name': 'Командный созвон',
                'room_type': 'video',
                'max_participants': 6,
                'is_public': True,
                'passcode': '4242',
            },
            format='json',
        )
        self.assertEqual(resp.status_code, 201)
        room = resp.json()
        self.assertEqual(room['name'], 'Командный созвон')
        self.assertEqual(room['room_type'], 'video')
        self.assertTrue(room['is_public'])
        self.assertFalse(room['is_permanent'])
        self.assertTrue(room['allow_guest_join'])
        self.assertTrue(room['has_passcode'])
        self.assertEqual(room['max_participants'], 6)
        self.assertIn('qr_code', room)

        # Create private temporary chat room
        chat_resp = self.client.post(
            '/api/rooms/create/',
            {'name': 'Секретный чат', 'room_type': 'chat', 'is_public': False},
            format='json',
        )
        self.assertEqual(chat_resp.status_code, 201)
        self.assertEqual(chat_resp.json()['room_type'], 'chat')

        # List public rooms returns starter permanent rooms + public temporary room (not private chat)
        list_resp = self.client.get('/api/rooms/')
        self.assertEqual(list_resp.status_code, 200)
        temp_rooms = list_resp.json()['temporary_rooms']
        self.assertEqual(len(temp_rooms), 1)
        self.assertEqual(temp_rooms[0]['room_id'], room['room_id'])

        # Join without passcode -> 403 PASSCODE_REQUIRED
        join_fail = self.client.post(
            '/api/rooms/join/',
            {'room_identifier': room['short_code'].lower()},
            format='json',
        )
        self.assertEqual(join_fail.status_code, 403)
        self.assertEqual(join_fail.json()['code'], 'PASSCODE_REQUIRED')

        # Join with valid passcode (case-insensitive short_code) -> 200
        join_ok = self.client.post(
            '/api/rooms/join/',
            {
                'room_identifier': room['short_code'].lower(),
                'passcode': '4242',
                'display_name': 'Егор',
            },
            format='json',
        )
        self.assertEqual(join_ok.status_code, 200)
        join_data = join_ok.json()
        self.assertTrue(join_data['success'])
        self.assertEqual(join_data['room_id'], room['room_id'])
        self.assertEqual(join_data['name'], 'Командный созвон')
        self.assertFalse(join_data['is_guest'])

        # Re-entry allowed even when room is at max capacity
        room_obj = Room.objects.get(room_id=room['room_id'])
        for idx in range(5):
            RoomManager.upsert_participant(str(room_obj.room_id), f'peer_{idx}', f'Peer {idx}')
        RoomManager.upsert_participant(str(room_obj.room_id), join_data['participant_id'], 'Егор')

        rejoin_ok = self.client.post(
            '/api/rooms/join/',
            {
                'room_identifier': room['room_id'],
                'passcode': '4242',
                'participant_id': join_data['participant_id'],
            },
            format='json',
        )
        self.assertEqual(rejoin_ok.status_code, 200)

        # Another participant rejected when full
        full_fail = self.client.post(
            '/api/rooms/join/',
            {
                'room_identifier': room['room_id'],
                'passcode': '4242',
                'participant_id': 'brand_new_peer',
            },
            format='json',
        )
        self.assertEqual(full_fail.status_code, 400)

        # Leave does NOT delete room
        leave_resp = self.client.post(
            f"/api/rooms/{room['room_id']}/leave/",
            {'participant_id': join_data['participant_id']},
            format='json',
        )
        self.assertEqual(leave_resp.status_code, 200)
        self.assertTrue(Room.objects.filter(room_id=room['room_id']).exists())

        # Messages endpoint returns messages sorted ASC with reply_to
        m1 = RoomManager.create_message(room_obj, 'u1', 'Alice', 'Привет всем!')
        m2 = RoomManager.create_message(room_obj, 'u2', 'Bob', 'Важный отчёт готов', reply_to_id=m1['id'])

        msg_resp = self.client.get(f"/api/rooms/{room['room_id']}/messages/")
        self.assertEqual(msg_resp.status_code, 200)
        msgs = msg_resp.json()['messages']
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]['text'], 'Привет всем!')
        self.assertEqual(msgs[1]['reply_to']['id'], m1['id'])

        # Search messages via ?q=
        search_resp = self.client.get(f"/api/rooms/{room['room_id']}/messages/?q=отчёт")
        self.assertEqual(search_resp.status_code, 200)
        self.assertEqual(len(search_resp.json()['messages']), 1)
        self.assertEqual(search_resp.json()['messages'][0]['id'], m2['id'])

        # Pin message and filter ?pinned=true
        pin_resp = self.client.post(f"/api/rooms/{room['room_id']}/messages/{m2['id']}/pin/")
        self.assertEqual(pin_resp.status_code, 200)
        self.assertTrue(pin_resp.json()['message']['is_pinned'])

        pinned_resp = self.client.get(f"/api/rooms/{room['room_id']}/messages/?pinned=true")
        self.assertEqual(pinned_resp.status_code, 200)
        self.assertEqual(len(pinned_resp.json()['messages']), 1)
        self.assertEqual(pinned_resp.json()['messages'][0]['id'], m2['id'])

        # Delete removes room
        del_resp = self.client.delete(f"/api/rooms/{room['room_id']}/delete/")
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(self.client.get(f"/api/rooms/{room['room_id']}/").status_code, 404)

    def test_guest_lookup_and_join_without_server_password(self):
        # Create temporary guest-enabled room & permanent non-guest room
        guest_room = self.client.post(
            '/api/rooms/create/',
            {'name': 'Гостевой звонок', 'room_type': 'video', 'allow_guest_join': True},
            format='json',
        ).json()
        perm_room = self.client.post(
            '/api/rooms/create/',
            {'name': 'Закрытый канал', 'room_type': 'chat', 'is_permanent': True, 'allow_guest_join': False},
            format='json',
        ).json()

        guest_client = APIClient()

        # Public lookup works without server login
        lookup_resp = guest_client.get(f"/api/rooms/lookup/{guest_room['short_code']}/")
        self.assertEqual(lookup_resp.status_code, 200)
        self.assertEqual(lookup_resp.json()['name'], 'Гостевой звонок')
        self.assertTrue(lookup_resp.json()['allow_guest_join'])

        # Guest cannot join permanent room with allow_guest_join=False -> 401
        perm_join = guest_client.post(
            '/api/rooms/join/',
            {'room_identifier': perm_room['short_code']},
            format='json',
        )
        self.assertEqual(perm_join.status_code, 401)

        # Guest CAN join temporary room without server login
        guest_join = guest_client.post(
            '/api/rooms/join/',
            {'room_identifier': guest_room['short_code'], 'display_name': 'Гость Иван'},
            format='json',
        )
        self.assertEqual(guest_join.status_code, 200)
        self.assertTrue(guest_join.json()['is_guest'])

        # Guest can fetch room info and messages
        self.assertEqual(guest_client.get(f"/api/rooms/{guest_room['room_id']}/").status_code, 200)
        self.assertEqual(guest_client.get(f"/api/rooms/{guest_room['room_id']}/messages/").status_code, 200)

    def test_upload_attachment_voice_and_20mb_limit(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media, MAX_UPLOAD_MB=1):
                room = self.client.post(
                    '/api/rooms/create/',
                    {'name': 'Файловый чат', 'room_type': 'chat'},
                    format='json',
                ).json()
                rid = room['room_id']

                # Upload small image
                img_file = SimpleUploadedFile('photo.png', b'\x89PNG\r\n\x1a\n1234', content_type='image/png')
                up_resp = self.client.post(
                    f'/api/rooms/{rid}/upload/',
                    {'file': img_file, 'text': 'Смотри фото'},
                    format='multipart',
                )
                self.assertEqual(up_resp.status_code, 201)
                msg = up_resp.json()['message']
                self.assertEqual(msg['text'], 'Смотри фото')
                self.assertEqual(msg['attachment']['type'], 'image')
                self.assertEqual(msg['attachment']['name'], 'photo.png')
                self.assertTrue(msg['attachment']['url'].startswith('/media/'))

                # Upload voice message with duration
                voice_file = SimpleUploadedFile('voice.webm', b'OggS12345', content_type='audio/webm')
                voice_resp = self.client.post(
                    f'/api/rooms/{rid}/upload/',
                    {'file': voice_file, 'attachment_type': 'voice', 'voice_duration': '12.5'},
                    format='multipart',
                )
                self.assertEqual(voice_resp.status_code, 201)
                vmsg = voice_resp.json()['message']
                self.assertEqual(vmsg['attachment']['type'], 'voice')
                self.assertAlmostEqual(vmsg['attachment']['duration'], 12.5)

                # Search by attachment_name works
                q_resp = self.client.get(f'/api/rooms/{rid}/messages/?q=photo.png')
                self.assertEqual(len(q_resp.json()['messages']), 1)

                # Oversized file -> 413 FILE_TOO_LARGE
                big_file = SimpleUploadedFile('huge.bin', b'x' * (1024 * 1024 + 10), content_type='application/octet-stream')
                big_resp = self.client.post(
                    f'/api/rooms/{rid}/upload/',
                    {'file': big_file},
                    format='multipart',
                )
                self.assertEqual(big_resp.status_code, 413)
                self.assertEqual(big_resp.json()['code'], 'FILE_TOO_LARGE')

    def test_passwordless_rooms_access(self):
        settings_obj = SystemSettings.get_settings()
        settings_obj.require_password = False
        settings_obj.save()

        anon_client = APIClient()
        resp = anon_client.get('/api/rooms/')
        self.assertEqual(resp.status_code, 200)


@override_settings(
    RATELIMIT_ENABLE=False,
    CHANNEL_LAYERS={'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}},
)
class VideoCallConsumerTests(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.application = URLRouter(websocket_urlpatterns)

    async def test_multi_party_signaling_chat_pin_and_lobby(self):
        from channels.db import database_sync_to_async

        room = await database_sync_to_async(RoomManager.create_room)(
            name='Mesh Test',
            room_type='voice',
            max_participants=5,
            is_public=True,
            is_permanent=True,
        )
        rid = str(room.room_id)

        lobby = WebsocketCommunicator(self.application, '/ws/lobby/')
        lobby_ok, _ = await lobby.connect()
        self.assertTrue(lobby_ok)

        c1 = WebsocketCommunicator(
            self.application,
            f'/ws/room/{rid}/?pid=p1&name=Alice&color=%237c3aed&in_call=true',
        )
        c2 = WebsocketCommunicator(
            self.application,
            f'/ws/room/{rid}/?pid=p2&name=Bob&color=%2306b6d4&in_call=true',
        )
        c3 = WebsocketCommunicator(
            self.application,
            f'/ws/room/{rid}/?pid=p3&name=Charlie&color=%2310b981&in_call=false',
        )

        # Connect p1 -> lobby gets rooms_updated
        connected1, _ = await c1.connect()
        self.assertTrue(connected1)
        state1 = await c1.receive_json_from()
        self.assertEqual(state1['type'], 'room_state')
        self.assertEqual(state1['self_id'], 'p1')
        self.assertEqual(state1['pinned_messages'], [])
        self.assertEqual(len(state1['participants']), 1)

        lobby_evt = await lobby.receive_json_from()
        self.assertEqual(lobby_evt['type'], 'rooms_updated')

        # Connect p2 -> p1 receives user_joined
        connected2, _ = await c2.connect()
        self.assertTrue(connected2)
        state2 = await c2.receive_json_from()
        self.assertEqual(state2['type'], 'room_state')
        self.assertEqual(len(state2['participants']), 2)
        await lobby.receive_json_from()

        joined_for_p1 = await c1.receive_json_from()
        self.assertEqual(joined_for_p1['type'], 'user_joined')
        self.assertEqual(joined_for_p1['participant']['participant_id'], 'p2')

        # Connect p3
        connected3, _ = await c3.connect()
        self.assertTrue(connected3)
        state3 = await c3.receive_json_from()
        self.assertEqual(len(state3['participants']), 3)
        await c1.receive_json_from()
        await c2.receive_json_from()
        await lobby.receive_json_from()

        # Targeted WebRTC offer from p1 -> p2 ONLY
        await c1.send_json_to({'type': 'offer', 'target': 'p2', 'offer': {'sdp': 'v=0', 'type': 'offer'}})
        offer_for_p2 = await c2.receive_json_from()
        self.assertEqual(offer_for_p2['type'], 'webrtc_offer')
        self.assertEqual(offer_for_p2['sender'], 'p1')
        self.assertTrue(await c3.receive_nothing())

        # Media state update triggers lobby rooms_updated too
        await c2.send_json_to({'type': 'media_state', 'state': {'audio': True, 'video': True}, 'in_call': True})
        ms_p1 = await c1.receive_json_from()
        ms_p3 = await c3.receive_json_from()
        self.assertEqual(ms_p1['type'], 'media_state_update')
        self.assertTrue(ms_p1['state']['audio'])
        self.assertTrue(ms_p3['in_call'])
        lobby_ms = await lobby.receive_json_from()
        self.assertEqual(lobby_ms['type'], 'rooms_updated')

        # Chat message persisted & broadcast to ALL including sender
        await c1.send_json_to({'type': 'chat_message', 'text': 'Всем привет!'})
        msg_p1 = await c1.receive_json_from()
        msg_p2 = await c2.receive_json_from()
        msg_p3 = await c3.receive_json_from()
        self.assertEqual(msg_p1['type'], 'chat_message')
        self.assertEqual(msg_p1['message']['text'], 'Всем привет!')
        self.assertIsNone(msg_p1['message']['attachment'])
        self.assertFalse(msg_p1['message']['is_pinned'])
        msg_id = msg_p1['message']['id']

        # Pin message via WS
        await c2.send_json_to({'type': 'pin_message', 'message_id': msg_id})
        pin_p1 = await c1.receive_json_from()
        pin_p2 = await c2.receive_json_from()
        pin_p3 = await c3.receive_json_from()
        self.assertEqual(pin_p1['type'], 'message_pinned')
        self.assertEqual(pin_p1['message_id'], msg_id)
        self.assertTrue(pin_p1['is_pinned'])
        self.assertEqual(pin_p1['pinned_by'], 'Bob')
        self.assertTrue(pin_p2['is_pinned'])
        self.assertTrue(pin_p3['is_pinned'])

        # Chat reaction toggle
        await c2.send_json_to({'type': 'chat_reaction', 'message_id': msg_id, 'emoji': '🔥'})
        r_p1 = await c1.receive_json_from()
        await c2.receive_json_from()
        await c3.receive_json_from()
        self.assertEqual(r_p1['type'], 'chat_reaction_update')
        self.assertEqual(r_p1['reactions'], {'🔥': ['p2']})

        # Typing indicator
        await c1.send_json_to({'type': 'typing', 'is_typing': True})
        t_p2 = await c2.receive_json_from()
        await c3.receive_json_from()
        self.assertEqual(t_p2['type'], 'typing')
        self.assertTrue(await c1.receive_nothing())

        # Call reaction
        await c3.send_json_to({'type': 'call_reaction', 'emoji': '👏'})
        cr1 = await c1.receive_json_from()
        await c2.receive_json_from()
        await c3.receive_json_from()
        self.assertEqual(cr1['type'], 'call_reaction')

        # Update profile
        await c3.send_json_to({'type': 'update_profile', 'display_name': 'Чарли', 'avatar_color': '#f59e0b'})
        up1 = await c1.receive_json_from()
        await c2.receive_json_from()
        await c3.receive_json_from()
        await lobby.receive_json_from()
        self.assertEqual(up1['type'], 'participant_updated')

        # Ping -> Pong
        await c1.send_json_to({'type': 'ping'})
        self.assertEqual((await c1.receive_json_from())['type'], 'pong')
        await lobby.send_json_to({'type': 'ping'})
        self.assertEqual((await lobby.receive_json_from())['type'], 'pong')

        # Disconnect all -> lobby notified, room persists
        await c1.disconnect()
        self.assertEqual((await c2.receive_json_from())['type'], 'user_left')
        await c3.receive_json_from()
        self.assertEqual((await lobby.receive_json_from())['type'], 'rooms_updated')

        await c2.disconnect()
        await c3.receive_json_from()
        await lobby.receive_json_from()
        await c3.disconnect()
        await lobby.receive_json_from()
        await lobby.disconnect()

        exists = await database_sync_to_async(Room.objects.filter(room_id=rid).exists)()
        self.assertTrue(exists)
        msg_count = await database_sync_to_async(RoomMessage.objects.filter(room_id=rid).count)()
        self.assertEqual(msg_count, 1)
