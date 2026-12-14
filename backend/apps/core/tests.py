from django.test import TestCase, override_settings
from rest_framework.test import APIClient


@override_settings(RATELIMIT_ENABLE=False)
class CoreConfigAndSettingsTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_public_config_defaults_max_upload_and_turns_ice_servers(self):
        with override_settings(
            MAX_UPLOAD_MB=20,
            STUN_URLS='stun:stun.example.org:3478',
            TURNS_URLS='turns:turn.example.org:5349?transport=tcp',
            TURN_URLS='turn:turn.example.org:3478?transport=udp',
            TURN_USERNAME='nebula',
            TURN_CREDENTIAL='secret',
        ):
            resp = self.client.get('/api/config/')
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data['site_name'], 'Nebula')
            self.assertTrue(data['require_password'])
            self.assertEqual(data['default_max_participants'], 12)
            self.assertTrue(data['allow_public_rooms'])
            self.assertEqual(data['room_expiry_hours'], 24)
            self.assertEqual(data['max_upload_mb'], 20)
            self.assertEqual(
                data['ice_servers'],
                [
                    {'urls': 'stun:stun.example.org:3478'},
                    {
                        'urls': 'turns:turn.example.org:5349?transport=tcp',
                        'username': 'nebula',
                        'credential': 'secret',
                    },
                    {
                        'urls': 'turn:turn.example.org:3478?transport=udp',
                        'username': 'nebula',
                        'credential': 'secret',
                    },
                ],
            )

    def test_settings_requires_admin_returns_403_even_for_logged_in_user(self):
        # Anonymous -> 403 ADMIN_REQUIRED
        resp = self.client.get('/api/settings/')
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()['code'], 'ADMIN_REQUIRED')

        # Regular site login is NOT enough for /api/settings/
        self.client.post('/api/auth/login/', {'password': 'admin123'}, format='json')
        resp2 = self.client.get('/api/settings/')
        self.assertEqual(resp2.status_code, 403)
        self.assertEqual(resp2.json()['code'], 'ADMIN_REQUIRED')

    def test_settings_patch_updates_fields_and_separate_passwords(self):
        # Unlock admin session
        admin_resp = self.client.post(
            '/api/auth/admin-login/',
            {'admin_password': 'admin123'},
            format='json',
        )
        self.assertEqual(admin_resp.status_code, 200)
        self.assertTrue(admin_resp.json()['is_admin'])

        custom_ice = [{'urls': 'stun:custom.stun.local:3478'}]
        patch_resp = self.client.patch(
            '/api/settings/',
            {
                'site_name': 'Nebula Pro',
                'require_password': True,
                'default_max_participants': 16,
                'allow_public_rooms': False,
                'room_expiry_hours': 48,
                'ice_servers_json': custom_ice,
                'new_password': 'sitepass99',
                'new_admin_password': 'adminpass77',
            },
            format='json',
        )
        self.assertEqual(patch_resp.status_code, 200)
        data = patch_resp.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['site_name'], 'Nebula Pro')
        self.assertEqual(data['default_max_participants'], 16)
        self.assertFalse(data['allow_public_rooms'])
        self.assertEqual(data['room_expiry_hours'], 48)
        self.assertEqual(data['ice_servers'], custom_ice)

        # Public config reflects custom ice_servers_json
        cfg_resp = self.client.get('/api/config/')
        self.assertEqual(cfg_resp.json()['ice_servers'], custom_ice)

        # Site password and admin password are independent
        new_client = APIClient()
        self.assertEqual(
            new_client.post('/api/auth/login/', {'password': 'adminpass77'}, format='json').status_code,
            401,
        )
        self.assertEqual(
            new_client.post('/api/auth/login/', {'password': 'sitepass99'}, format='json').status_code,
            200,
        )
        self.assertEqual(
            new_client.post('/api/auth/admin-login/', {'admin_password': 'sitepass99'}, format='json').status_code,
            401,
        )
        self.assertEqual(
            new_client.post('/api/auth/admin-login/', {'admin_password': 'adminpass77'}, format='json').status_code,
            200,
        )

    def test_health_check(self):
        resp = self.client.get('/api/health/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['status'], 'healthy')
