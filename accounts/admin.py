from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    readonly_fields = ('location_consent_given_at', 'location_consent_revoked_at', 'created_at', 'updated_at')


@admin.register(User)
class FamilyUserAdmin(UserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Family Role', {'fields': ('role', 'email_verified', 'is_active_session')}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'location_consent', 'theme_preference', 'battery_level')
    list_filter = ('location_consent', 'theme_preference')
    search_fields = ('user__username', 'user__email', 'phone_number')
