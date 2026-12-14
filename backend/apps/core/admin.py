# apps/core/admin.py - Админка для управления системными настройками
import logging
from datetime import timedelta

from django import forms
from django.conf import settings as django_settings
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.html import format_html

from .models import SystemSettings, RoomActivityLog

logger = logging.getLogger(__name__)


class SystemSettingsForm(forms.ModelForm):
    """Кастомная форма для системных настроек"""
    new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Новый пароль',
        help_text='Введите новый пароль для входа в систему (минимум 4 символа)'
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Подтвердите пароль',
        help_text='Повторите новый пароль'
    )

    class Meta:
        model = SystemSettings
        fields = [
            'site_name',
            'require_password',
            'default_max_participants',
            'allow_public_rooms',
            'room_expiry_hours',
            'ice_servers_json',
            'is_active',
        ]

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if new_password or confirm_password:
            if not new_password:
                raise ValidationError('Введите новый пароль')
            if not confirm_password:
                raise ValidationError('Подтвердите пароль')
            if new_password != confirm_password:
                raise ValidationError('Пароли не совпадают')
            if len(new_password) < 4:
                raise ValidationError('Пароль должен содержать минимум 4 символа')

        return cleaned_data


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    """Админ-интерфейс для управления системными настройками"""
    form = SystemSettingsForm
    list_display = (
        'id', 'site_name', 'require_password',
        'default_max_participants', 'allow_public_rooms',
        'is_active', 'updated_at', 'password_status'
    )
    list_filter = ('is_active', 'require_password', 'allow_public_rooms')
    readonly_fields = ('created_at', 'updated_at', 'password_hash_preview')

    fieldsets = (
        ('Основные настройки', {
            'fields': (
                'site_name',
                'require_password',
                'default_max_participants',
                'allow_public_rooms',
                'room_expiry_hours',
                'is_active',
            )
        }),
        ('WebRTC (STUN / TURN)', {
            'fields': ('ice_servers_json',),
            'description': 'JSON-список ICE-серверов (оставьте пустым для использования переменных окружения)'
        }),
        ('Безопасность', {
            'fields': ('new_password', 'confirm_password', 'password_hash_preview'),
            'description': 'Установите новый пароль для доступа к системе'
        }),
        ('Информация', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def save_model(self, request, obj, form, change):
        new_password = form.cleaned_data.get('new_password')
        obj.pk = 1

        try:
            existing_obj = SystemSettings.objects.get(pk=1)
            if not new_password:
                obj.access_password_hash = existing_obj.access_password_hash
        except SystemSettings.DoesNotExist:
            if not new_password:
                obj.set_password(getattr(django_settings, 'DEFAULT_ACCESS_PASSWORD', 'admin123'))

        if new_password:
            obj.set_password(new_password)
            self.message_user(request, 'Пароль успешно изменен', level=messages.SUCCESS)

        if not obj.access_password_hash:
            obj.set_password(getattr(django_settings, 'DEFAULT_ACCESS_PASSWORD', 'admin123'))

        obj.save()

    def password_status(self, obj):
        if obj.access_password_hash:
            return format_html('<span style="color: green;">✓ Установлен</span>')
        return format_html('<span style="color: red;">✗ Не установлен</span>')
    password_status.short_description = 'Статус пароля'

    def password_hash_preview(self, obj):
        if obj.access_password_hash:
            hash_preview = (
                obj.access_password_hash[:20] + '...'
                if len(obj.access_password_hash) > 20
                else obj.access_password_hash
            )
            return format_html(
                '<code style="background: #f8f9fa; padding: 2px 6px; border-radius: 3px;">{}</code>',
                hash_preview
            )
        return 'Пароль не установлен'
    password_hash_preview.short_description = 'Хеш пароля'

    def has_add_permission(self, request):
        return not SystemSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RoomActivityLog)
class RoomActivityLogAdmin(admin.ModelAdmin):
    """Админ-интерфейс для просмотра логов активности комнат"""
    list_display = ('room_id_short', 'action', 'participant_count', 'timestamp', 'ip_address')
    list_filter = ('action', 'timestamp')
    search_fields = ('room_id',)
    readonly_fields = ('room_id', 'action', 'timestamp', 'participant_count', 'ip_address', 'user_agent_hash')
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)

    def room_id_short(self, obj):
        if obj.room_id:
            return f"{obj.room_id[:8]}..."
        return 'N/A'
    room_id_short.short_description = 'Room ID'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    actions = ['delete_old_logs']

    def delete_old_logs(self, request, queryset):
        old_date = timezone.now() - timedelta(days=30)
        count = RoomActivityLog.objects.filter(timestamp__lt=old_date).delete()[0]
        self.message_user(request, f'Удалено {count} старых записей (старше 30 дней)')
    delete_old_logs.short_description = 'Удалить логи старше 30 дней'


admin.site.site_header = 'Nebula Administration'
admin.site.site_title = 'Nebula Admin'
admin.site.index_title = 'Управление системой Nebula'
