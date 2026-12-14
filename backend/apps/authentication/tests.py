from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.core.models import SystemSettings


@override_settings(RATELIMIT_ENABLE=False)
class AuthenticationViewsTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_login_with_password_and_display_name(self):
        # Missing password -> 400
        resp = self.client.post('/api/auth/login/', {}, format='json')
        self.assertEqual(resp.status_code, 400)

        # Wrong password -> 401
        resp = self.client.post('/api/auth/login/', {'password': 'wrong'}, format='json')
        self.assertEqual(resp.status_code, 401)

        # Valid password + display_name -> 200
        resp = self.client.post(
            '/api/auth/login/',
            {'password': 'admin123', 'display_name': 'Алексей'},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['display_name'], 'Алексей')
        self.assertFalse(data['is_admin'])

        # Check auth reflects display_name and is_admin
        check_resp = self.client.get('/api/auth/check/')
        self.assertEqual(check_resp.status_code, 200)
        check_data = check_resp.json()
        self.assertTrue(check_data['authenticated'])
        self.assertTrue(check_data['require_password'])
        self.assertFalse(check_data['is_admin'])
        self.assertEqual(check_data['display_name'], 'Алексей')

        # Admin login & admin logout
        self.assertEqual(
            self.client.post('/api/auth/admin-login/', {'admin_password': 'bad'}, format='json').status_code,
            401,
        )
        admin_ok = self.client.post('/api/auth/admin-login/', {'admin_password': 'admin123'}, format='json')
        self.assertEqual(admin_ok.status_code, 200)
        self.assertTrue(self.client.get('/api/auth/check/').json()['is_admin'])

        admin_out = self.client.post('/api/auth/admin-logout/')
        self.assertEqual(admin_out.status_code, 200)
        self.assertFalse(self.client.get('/api/auth/check/').json()['is_admin'])
        self.assertTrue(self.client.get('/api/auth/check/').json()['authenticated'])

        # Logout clears session
        logout_resp = self.client.post('/api/auth/logout/')
        self.assertEqual(logout_resp.status_code, 200)
        self.assertFalse(self.client.get('/api/auth/check/').json()['authenticated'])

    def test_passwordless_mode_auto_authenticates(self):
        settings_obj = SystemSettings.get_settings()
        settings_obj.require_password = False
        settings_obj.save()

        check_resp = self.client.get('/api/auth/check/')
        self.assertEqual(check_resp.status_code, 200)
        check_data = check_resp.json()
        self.assertTrue(check_data['authenticated'])
        self.assertFalse(check_data['require_password'])
        self.assertFalse(check_data['is_admin'])
        self.assertIsNotNone(check_data['session_key'])

        login_resp = self.client.post(
            '/api/auth/login/',
            {'display_name': 'Мария'},
            format='json',
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertTrue(login_resp.json()['success'])
        self.assertEqual(login_resp.json()['display_name'], 'Мария')
