from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Booking, BookingLog

@receiver(post_save, sender=Booking)
def booking_status_handler(sender, instance, created, **kwargs):
    if not created and instance.status == "cancelled":
        BookingLog.objects.create(booking=instance, message=f"Booking cancelled by {instance.user.username}")
        simulate_email(instance)

def simulate_email(booking):
    _ = booking.id

