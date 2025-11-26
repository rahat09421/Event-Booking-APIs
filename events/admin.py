from django.contrib import admin
from .models import Event, TicketType, Booking, RequestLog, BookingLog

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "created_by", "is_published")

@admin.register(TicketType)
class TicketTypeAdmin(admin.ModelAdmin):
    list_display = ("event", "name", "price", "total_seats", "available_seats")

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("user", "ticket_type", "quantity", "status", "created_at")

@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    list_display = ("path", "username", "execution_ms", "created_at")

@admin.register(BookingLog)
class BookingLogAdmin(admin.ModelAdmin):
    list_display = ("booking", "message", "created_at")

