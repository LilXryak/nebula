# core/models.py - Core system models for Nebula
from django.conf import settings as django_settings
from django.contrib.auth.hashers import make_password, check_password
from django.db import models
from django.utils import timezone


DEFAULT_STUN_SERVERS = [
    {'urls': 'stun:stun.l.google.com:19302'},
    {'urls': 'stun:stun1.l.google.com:19302'},
]


class SystemSettings(models.Model):
    """
    Model for storing system-wide runtime settings like access password,
    admin password, room defaults, and WebRTC ICE servers.
    Follows singleton pattern (pk=1).
    """
    access_password_hash = models.CharField(
        max_length=255,
        help_text="Hashed password for system access"
    )
    admin_password_hash = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text="Hashed password for admin settings panel"
    )
    site_name = models.CharField(
        max_length=120,
        default='Nebula',
        help_text="Public display name of this Nebula instance"
    )
    require_password = models.BooleanField(
        default=True,
        help_text="Whether users must enter the site password to access Nebula"
    )
    default_max_participants = models.PositiveIntegerField(
        default=12,
        help_text="Default participant limit for new rooms"
    )
    allow_public_rooms = models.BooleanField(
        default=True,
        help_text="Allow creating public rooms listed on the dashboard"
    )
    room_expiry_hours = models.PositiveIntegerField(
        default=24,
        help_text="Default lifetime of temporary rooms in hours"
    )
    ice_servers_json = models.JSONField(
        default=list,
        blank=True,
        help_text="Optional custom WebRTC ICE servers list (overrides env STUN/TURN when non-empty)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "System Settings"
        verbose_name_plural = "System Settings"

    def set_password(self, raw_password):
        """Set and hash the site access password"""
        self.access_password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        """Check if provided password matches stored site access hash"""
        if not raw_password:
            return False
        return check_password(raw_password, self.access_password_hash)

    def set_admin_password(self, raw_password):
        """Set and hash the separate admin settings password"""
        self.admin_password_hash = make_password(raw_password)

    def check_admin_password(self, raw_password):
        """Check if provided password matches stored admin password hash"""
        if not raw_password:
            return False
        target_hash = self.admin_password_hash or self.access_password_hash
        if not target_hash:
            return False
        return check_password(raw_password, target_hash)

    def get_ice_servers(self):
        """
        Return WebRTC ICE servers list:
        1. Custom `ice_servers_json` if configured and non-empty.
        2. Otherwise construct from env `STUN_URLS`, `TURNS_URLS`, `TURN_URLS`,
           `TURN_USERNAME`, `TURN_CREDENTIAL`.
        3. Fallback to Google STUN servers.
        """
        if isinstance(self.ice_servers_json, list) and len(self.ice_servers_json) > 0:
            return self.ice_servers_json

        servers = []
        seen_urls = set()

        stun_raw = getattr(django_settings, 'STUN_URLS', '') or ''
        for url in [u.strip() for u in stun_raw.split(',') if u.strip()]:
            if url not in seen_urls:
                servers.append({'urls': url})
                seen_urls.add(url)

        turns_raw = getattr(django_settings, 'TURNS_URLS', '') or ''
        turn_raw = getattr(django_settings, 'TURN_URLS', '') or ''
        turn_username = getattr(django_settings, 'TURN_USERNAME', '') or ''
        turn_credential = getattr(django_settings, 'TURN_CREDENTIAL', '') or ''

        combined_turn_urls = [
            u.strip()
            for raw in (turns_raw, turn_raw)
            for u in raw.split(',')
            if u.strip()
        ]
        for url in combined_turn_urls:
            if url in seen_urls:
                continue
            entry = {'urls': url}
            if turn_username:
                entry['username'] = turn_username
            if turn_credential:
                entry['credential'] = turn_credential
            servers.append(entry)
            seen_urls.add(url)

        if not servers:
            return list(DEFAULT_STUN_SERVERS)

        return servers

    def to_public_config(self):
        """Public config dictionary returned by GET /api/config/"""
        return {
            'site_name': self.site_name,
            'require_password': self.require_password,
            'default_max_participants': self.default_max_participants,
            'allow_public_rooms': self.allow_public_rooms,
            'room_expiry_hours': self.room_expiry_hours,
            'max_upload_mb': getattr(django_settings, 'MAX_UPLOAD_MB', 20),
            'ice_servers': self.get_ice_servers(),
        }

    def to_admin_dict(self):
        """Full settings dictionary returned by GET/PATCH /api/settings/"""
        data = self.to_public_config()
        data['ice_servers_json'] = self.ice_servers_json if isinstance(self.ice_servers_json, list) else []
        data['updated_at'] = self.updated_at.isoformat() if self.updated_at else None
        return data

    @classmethod
    def get_settings(cls):
        """Get or create singleton system settings instance"""
        default_password = getattr(django_settings, 'DEFAULT_ACCESS_PASSWORD', 'admin123')
        default_admin_password = getattr(django_settings, 'DEFAULT_ADMIN_PASSWORD', default_password)

        settings_obj = cls.objects.filter(pk=1).first()
        if not settings_obj:
            require_password = getattr(django_settings, 'REQUIRE_ACCESS_PASSWORD', True)
            max_participants = getattr(django_settings, 'MAX_PARTICIPANTS_PER_ROOM', 12)
            room_expiry = getattr(django_settings, 'ROOM_EXPIRY_HOURS', 24)
            access_hash = make_password(default_password)
            admin_hash = (
                access_hash
                if default_admin_password == default_password
                else make_password(default_admin_password)
            )
            settings_obj = cls.objects.create(
                pk=1,
                access_password_hash=access_hash,
                admin_password_hash=admin_hash,
                site_name='Nebula',
                require_password=require_password,
                default_max_participants=max_participants,
                allow_public_rooms=True,
                room_expiry_hours=room_expiry,
                ice_servers_json=[],
                is_active=True,
            )
        else:
            settings_obj.refresh_from_db()
            if not settings_obj.admin_password_hash:
                if default_admin_password != default_password:
                    settings_obj.admin_password_hash = make_password(default_admin_password)
                else:
                    settings_obj.admin_password_hash = settings_obj.access_password_hash or make_password(
                        default_admin_password
                    )
                cls.objects.filter(pk=1).update(admin_password_hash=settings_obj.admin_password_hash)
        return settings_obj

    def save(self, *args, **kwargs):
        """Ensure only one settings instance exists (pk=1)"""
        self.pk = 1
        default_password = getattr(django_settings, 'DEFAULT_ACCESS_PASSWORD', 'admin123')
        default_admin_password = getattr(django_settings, 'DEFAULT_ADMIN_PASSWORD', default_password)

        if not self.access_password_hash:
            self.access_password_hash = make_password(default_password)
        if not self.admin_password_hash:
            self.admin_password_hash = (
                self.access_password_hash
                if default_admin_password == default_password
                else make_password(default_admin_password)
            )

        if SystemSettings.objects.filter(pk=1).exists():
            now = timezone.now()
            SystemSettings.objects.filter(pk=1).update(
                access_password_hash=self.access_password_hash,
                admin_password_hash=self.admin_password_hash,
                site_name=self.site_name,
                require_password=self.require_password,
                default_max_participants=self.default_max_participants,
                allow_public_rooms=self.allow_public_rooms,
                room_expiry_hours=self.room_expiry_hours,
                ice_servers_json=self.ice_servers_json if isinstance(self.ice_servers_json, list) else [],
                is_active=self.is_active,
                updated_at=now,
            )
            try:
                db_obj = SystemSettings.objects.get(pk=1)
                self.id = db_obj.id
                self.created_at = db_obj.created_at
                self.updated_at = db_obj.updated_at
            except SystemSettings.DoesNotExist:
                pass
        else:
            kwargs['force_insert'] = True
            kwargs['force_update'] = False
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Prevent deletion of system settings"""
        pass

    def __str__(self):
        ts = self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else 'new'
        return f"System Settings ({self.site_name}, Updated: {ts})"


class RoomActivityLog(models.Model):
    """
    Model for logging room activities without storing personal data.
    Used for analytics and system monitoring.
    """
    ACTION_CHOICES = [
        ('created', 'Room Created'),
        ('joined', 'User Joined'),
        ('left', 'User Left'),
        ('expired', 'Room Expired'),
        ('deleted', 'Room Deleted'),
    ]

    room_id = models.CharField(max_length=36, db_index=True)  # UUID
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    participant_count = models.PositiveIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        help_text="Hashed user agent for basic analytics"
    )

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['room_id', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
        verbose_name = "Room Activity Log"
        verbose_name_plural = "Room Activity Logs"

    def __str__(self):
        return f"{self.get_action_display()} - {self.room_id[:8]}... at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
