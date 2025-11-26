from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from .models import Event, TicketType, Booking

class TicketTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketType
        fields = ["id", "name", "price", "total_seats", "available_seats"]

class EventSerializer(serializers.ModelSerializer):
    ticket_types = TicketTypeSerializer(source="tickettype_set", many=True, read_only=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "date",
            "created_by",
            "is_published",
            "created_at",
            "ticket_types",
        ]
        read_only_fields = ["created_by", "created_at"]

    def validate_date(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("event date must not be in the past")
        return value

    def create(self, validated_data):
        event = Event.objects.create(**validated_data)
        defaults = [
            {"name": "regular", "price": 0, "total_seats": 0, "available_seats": 0},
            {"name": "vip", "price": 0, "total_seats": 0, "available_seats": 0},
            {"name": "student", "price": 0, "total_seats": 0, "available_seats": 0},
        ]
        TicketType.objects.bulk_create(
            [TicketType(event=event, **d) for d in defaults]
        )
        return event

class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["id", "user", "ticket_type", "quantity", "status", "created_at"]
        read_only_fields = ["status", "created_at", "user"]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("quantity must be greater than 0")
        return value

    def validate(self, attrs):
        ticket_type = attrs.get("ticket_type")
        quantity = attrs.get("quantity")
        if ticket_type and quantity and quantity > ticket_type.available_seats:
            raise serializers.ValidationError("quantity exceeds available seats")
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["user"] = user
        with transaction.atomic():
            tt = TicketType.objects.select_for_update().get(pk=validated_data["ticket_type"].pk)
            if validated_data["quantity"] > tt.available_seats:
                raise serializers.ValidationError("quantity exceeds available seats")
            tt.available_seats -= validated_data["quantity"]
            tt.save(update_fields=["available_seats"])
            booking = Booking.objects.create(**validated_data)
            booking.status = "confirmed"
            booking.save(update_fields=["status"])
        return booking
