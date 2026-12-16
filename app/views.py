
from django.db import transaction
from django.db.models import Q

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

from .permissions import IsManagerOrReadOnly

from .models import (
    User,
    Table,
    MenuItem,
    Order,
    OrderItem,
    Payment,
)

from .serializers import (
    RegisterSerializer,
    TableSerializer,
    MenuItemSerializer,
    OrderSerializer,
    OrderCreateSerializer,
    OrderItemSerializer,
    PaymentSerializer,
)


# =========================
# HELPER FUNCTIONS
# =========================

def is_staff_or_manager(user):
    return user.role in [
        User.Role.STAFF,
        User.Role.MANAGER,
    ]


def require_staff_or_manager(user):
    if not is_staff_or_manager(user):
        raise PermissionDenied(
            "Only staff and managers can perform this action."
        )


def get_active_order_statuses():
    return [
        status_value
        for status_value, _ in Order.Status.choices
        if status_value not in [
            Order.Status.COMPLETED,
            Order.Status.CANCELLED,
        ]
    ]


# =========================
# AUTHENTICATION
# =========================

class RegisterView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(APIView):

    permission_classes = [permissions.AllowAny]

    def post(self, request):

        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {"detail": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(email=email)

        except User.DoesNotExist:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.check_password(password):
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return Response(
                {"detail": "Account is disabled."},
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = RefreshToken.for_user(user)

        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
            }
        })


class MeView(APIView):

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get(self, request):

        user = request.user

        return Response({
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
        })


# =========================
# TABLE MANAGEMENT
# =========================

class TableListCreateView(generics.ListCreateAPIView):

    serializer_class = TableSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        # Staff and managers see all tables.
        if is_staff_or_manager(user):
            return Table.objects.all().order_by(
                "table_number"
            )

        # Find tables with this customer's active orders.
        my_active_tables = Order.objects.filter(
            customer=user,
            status__in=get_active_order_statuses()
        ).values_list(
            "table_id",
            flat=True
        )

        # Customers see available tables and their own occupied tables.
        return Table.objects.filter(
            Q(status=Table.Status.AVAILABLE)
            | Q(id__in=my_active_tables)
        ).distinct().order_by(
            "table_number"
        )

    def perform_create(self, serializer):

        if self.request.user.role != User.Role.MANAGER:
            raise PermissionDenied(
                "Only managers can create tables."
            )

        serializer.save()


class TableDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Table.objects.all()
    serializer_class = TableSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_object(self):

        table = super().get_object()
        user = self.request.user

        if user.role == User.Role.CUSTOMER:

            # Customers can access available tables.
            if table.status == Table.Status.AVAILABLE:
                return table

            # Customers can access their own occupied tables.
            has_active_order = Order.objects.filter(
                table=table,
                customer=user,
                status__in=get_active_order_statuses()
            ).exists()

            if not has_active_order:
                raise PermissionDenied(
                    "This table is not available to you."
                )

        return table

    def perform_update(self, serializer):

        if not is_staff_or_manager(self.request.user):
            raise PermissionDenied(
                "Only staff and managers can update tables."
            )

        serializer.save()

    def perform_destroy(self, instance):

        if self.request.user.role != User.Role.MANAGER:
            raise PermissionDenied(
                "Only managers can delete tables."
            )

        instance.delete()


# =========================
# MENU MANAGEMENT
# =========================

class MenuItemListCreateView(generics.ListCreateAPIView):

    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [
        IsManagerOrReadOnly
    ]


class MenuItemDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [
        IsManagerOrReadOnly
    ]


# =========================
# ORDER MANAGEMENT
# =========================

class OrderListCreateView(generics.ListCreateAPIView):

    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = Order.objects.select_related(
            "customer",
            "table"
        ).prefetch_related(
            "items__menu_item"
        ).order_by("-created_at")

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                customer=user
            )

        return Order.objects.none()

    def get_serializer_class(self):

        if self.request.method == "POST":
            return OrderCreateSerializer

        return OrderSerializer

    def perform_create(self, serializer):

        user = self.request.user

        if user.role != User.Role.CUSTOMER:
            raise PermissionDenied(
                "Only customers can place orders."
            )

        serializer.save(
            customer=user
        )


class OrderDetailView(generics.RetrieveAPIView):

    serializer_class = OrderSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = Order.objects.select_related(
            "customer",
            "table"
        ).prefetch_related(
            "items__menu_item"
        )

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                customer=user
            )

        return Order.objects.none()


# =========================
# ORDER STATUS MANAGEMENT
# =========================

class OrderStatusUpdateView(APIView):

    permission_classes = [
        permissions.IsAuthenticated
    ]

    @transaction.atomic
    def patch(self, request, pk):

        require_staff_or_manager(request.user)

        try:
            # Find the order first to identify its table.
            order_reference = Order.objects.only(
                "id",
                "table_id"
            ).get(pk=pk)

        except Order.DoesNotExist:
            return Response(
                {"detail": "Order not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Lock the table first for consistent transaction ordering.
        table = Table.objects.select_for_update().get(
            pk=order_reference.table_id
        )

        # Lock and retrieve the order.
        order = Order.objects.select_for_update().get(
            pk=pk
        )

        new_status = request.data.get("status")

        valid_statuses = [
            choice[0]
            for choice in Order.Status.choices
        ]

        if new_status not in valid_statuses:
            raise ValidationError({
                "status": "Invalid order status."
            })

        if order.status in [
            Order.Status.COMPLETED,
            Order.Status.CANCELLED,
        ]:
            raise ValidationError({
                "status": "This order is already closed."
            })

        # Update order status.
        order.status = new_status

        order.save(
            update_fields=[
                "status",
                "updated_at"
            ]
        )

        # Release the table after completion or cancellation.
        if new_status in [
            Order.Status.COMPLETED,
            Order.Status.CANCELLED,
        ]:

            active_orders = Order.objects.filter(
                table=table,
                status__in=get_active_order_statuses()
            )

            if not active_orders.exists():

                table.status = Table.Status.AVAILABLE

                table.save(
                    update_fields=["status"]
                )

        serializer = OrderSerializer(order)

        return Response(serializer.data)


# =========================
# ORDER ITEMS
# READ-ONLY ACCESS
# =========================

class OrderItemListCreateView(generics.ListAPIView):

    serializer_class = OrderItemSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = OrderItem.objects.select_related(
            "order",
            "menu_item"
        )

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                order__customer=user
            )

        return OrderItem.objects.none()


class OrderItemDetailView(generics.RetrieveAPIView):

    serializer_class = OrderItemSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = OrderItem.objects.select_related(
            "order",
            "menu_item"
        )

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                order__customer=user
            )

        return OrderItem.objects.none()


# =========================
# PAYMENT MANAGEMENT
# READ-ONLY ACCESS FOR NOW
# =========================

class PaymentListCreateView(generics.ListAPIView):

    serializer_class = PaymentSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = Payment.objects.select_related(
            "order",
            "order__customer"
        )

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                order__customer=user
            )

        return Payment.objects.none()


class PaymentDetailView(generics.RetrieveAPIView):

    serializer_class = PaymentSerializer
    permission_classes = [
        permissions.IsAuthenticated
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = Payment.objects.select_related(
            "order",
            "order__customer"
        )

        if is_staff_or_manager(user):
            return queryset

        if user.role == User.Role.CUSTOMER:
            return queryset.filter(
                order__customer=user
            )

        return Payment.objects.none()
