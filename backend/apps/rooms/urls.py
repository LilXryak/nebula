# rooms/urls.py - Room management URL patterns
from django.urls import path
from . import views

app_name = 'rooms'

urlpatterns = [
    path('', views.list_rooms, name='list'),
    path('create/', views.create_room, name='create'),
    path('join/', views.join_room, name='join'),
    path('lookup/<str:code>/', views.lookup_room, name='lookup'),
    path('<str:room_id>/', views.get_room, name='get'),
    path('<str:room_id>/messages/', views.get_room_messages, name='messages'),
    path('<str:room_id>/messages/<str:message_id>/pin/', views.toggle_pin_message, name='pin_message'),
    path('<str:room_id>/upload/', views.upload_attachment, name='upload'),
    path('<str:room_id>/leave/', views.leave_room, name='leave'),
    path('<str:room_id>/delete/', views.delete_room, name='delete'),
]
