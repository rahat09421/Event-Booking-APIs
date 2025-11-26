from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from .models import Event, TicketType, Booking
from .serializers import EventSerializer, BookingSerializer
from .permissions import IsOwnerOrReadOnly

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all().select_related("created_by")
    serializer_class = EventSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "list" and not self.request.user.is_authenticated:
            qs = qs.published()
        date = self.request.query_params.get("date")
        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")
        pub = self.request.query_params.get("is_published")
        if date:
            qs = qs.filter(date=date)
        if pub is not None:
            qs = qs.filter(is_published=pub.lower() == "true")
        if min_price or max_price:
            qs = qs.filter(tickettype__price__gte=min_price or 0)
            if max_price:
                qs = qs.filter(tickettype__price__lte=max_price)
        return qs.prefetch_related("tickettype_set")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @method_decorator(cache_page(60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=False, permission_classes=[IsAuthenticated])
    def by_owner(self, request):
        qs = Event.objects.filter(created_by=request.user).prefetch_related("tickettype_set")
        page = self.paginate_queryset(qs)
        if page is not None:
            s = self.get_serializer(page, many=True)
            return self.get_paginated_response(s.data)
        s = self.get_serializer(qs, many=True)
        return Response(s.data)

    @action(detail=False)
    def with_revenue(self, request):
        qs = Event.objects.with_total_revenue().prefetch_related("tickettype_set")
        page = self.paginate_queryset(qs)
        data = []
        for e in page or qs:
            d = EventSerializer(e, context={"request": request}).data
            d["total_revenue"] = e.total_revenue or 0
            data.append(d)
        if page is not None:
            return self.get_paginated_response(data)
        return Response(data)

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all().select_related("user", "ticket_type", "ticket_type__event")
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action in ["create", "cancel"]:
            return [IsAuthenticated()]
        return super().get_permissions()

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.status == "cancelled":
            return Response({"detail": "already cancelled"}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            tt = TicketType.objects.select_for_update().get(pk=booking.ticket_type_id)
            tt.available_seats += booking.quantity
            tt.save(update_fields=["available_seats"])
            booking.status = "cancelled"
            booking.save(update_fields=["status"])
        return Response({"detail": "cancelled"})