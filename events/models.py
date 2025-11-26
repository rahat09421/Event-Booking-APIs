from django.conf import settings
from django.db import models
from django.utils import timezone

class EventQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)

    def with_total_revenue(self):
        from django.db.models import Sum, F, DecimalField, ExpressionWrapper
        revenue_expr = ExpressionWrapper(
            F("tickettype__price") * F("tickettype__booking__quantity"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
        return self.annotate(total_revenue=Sum(revenue_expr))

class Event(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    date = models.DateTimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = EventQuerySet.as_manager()

    def __str__(self):
        return self.title

class TicketType(models.Model):
    NAME_CHOICES = [
        ("regular", "regular"),
        ("vip", "vip"),
        ("student", "student"),
    ]
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    name = models.CharField(max_length=32, choices=NAME_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    total_seats = models.PositiveIntegerField()
    available_seats = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.event_id}:{self.name}"

class Booking(models.Model):
    STATUS_CHOICES = [
        ("pending", "pending"),
        ("confirmed", "confirmed"),
        ("cancelled", "cancelled"),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE, related_name="booking")
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

class RequestLog(models.Model):
    path = models.CharField(max_length=512)
    username = models.CharField(max_length=150)
    execution_ms = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

class BookingLog(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
