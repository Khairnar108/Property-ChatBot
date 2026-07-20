from django.contrib import admin
from .models import Property, Booking, ChatMessage


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ("title", "property_type", "purpose", "city", "price", "bedrooms", "is_available")
    list_filter = ("property_type", "purpose", "city", "furnished", "is_available")
    search_fields = ("title", "city", "area", "description")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "property", "visit_date", "visit_time", "status")
    list_filter = ("status",)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "message", "timestamp")
    readonly_fields = ("timestamp",)
