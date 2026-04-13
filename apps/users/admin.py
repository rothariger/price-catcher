from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'notification_email', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'locale')
    search_fields = ('username', 'email', 'notification_email')
    fieldsets = UserAdmin.fieldsets + (
        ('Preferencias', {'fields': ('notification_email', 'locale')}),
    )
