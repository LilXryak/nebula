from django.contrib import admin
from .models import Room, RoomMessage


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = (
        'short_code',
        'name',
        'room_type',
        'is_permanent',
        'is_public',
        'allow_guest_join',
        'max_participants',
        'is_active',
        'created_at',
        'expires_at',
    )
    list_filter = ('room_type', 'is_permanent', 'is_public', 'allow_guest_join', 'is_active', 'created_at')
    search_fields = ('short_code', 'name', 'room_id')
    readonly_fields = ('room_id', 'created_at')


@admin.register(RoomMessage)
class RoomMessageAdmin(admin.ModelAdmin):
    list_display = ('room', 'sender_name', 'short_text', 'attachment_type', 'is_pinned', 'is_system', 'created_at')
    list_filter = ('attachment_type', 'is_pinned', 'is_system', 'created_at')
    search_fields = ('sender_name', 'text', 'attachment_name', 'room__short_code')
    readonly_fields = ('id', 'created_at')

    def short_text(self, obj):
        return obj._preview_text()[:60]
    short_text.short_description = 'Text'
