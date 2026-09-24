from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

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
    OrderItemSerializer,
    PaymentSerializer,
)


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

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {"detail": "Invalid email or password."},
                status=401
            )

        if not user.check_password(password):
            return Response(
                {"detail": "Invalid email or password."},
                status=401
            )

        if not user.is_active:
            return Response(
                {"detail": "Account is disabled."},
                status=403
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
    permission_classes = [permissions.IsAuthenticated]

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
# TABLE
# =========================

class TableListCreateView(generics.ListCreateAPIView):
    queryset = Table.objects.all()
    serializer_class = TableSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.MANAGER:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers can create tables."
            )

        serializer.save()


class TableDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Table.objects.all()
    serializer_class = TableSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_update(self, serializer):
        if self.request.user.role not in [
            User.Role.MANAGER,
            User.Role.STAFF,
        ]:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers and staff can update tables."
            )

        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.role != User.Role.MANAGER:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers can delete tables."
            )

        instance.delete()


# =========================
# MENU
# =========================

class MenuItemListCreateView(generics.ListCreateAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.MANAGER:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers can create menu items."
            )

        serializer.save()


class MenuItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_update(self, serializer):
        if self.request.user.role not in [
            User.Role.MANAGER,
            User.Role.STAFF,
        ]:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers and staff can update menu items."
            )

        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.role != User.Role.MANAGER:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "Only managers can delete menu items."
            )

        instance.delete()


# =========================
# ORDERS
# =========================

class OrderListCreateView(generics.ListCreateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]


# =========================
# ORDER ITEMS
# =========================

class OrderItemListCreateView(generics.ListCreateAPIView):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]


class OrderItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]


# =========================
# PAYMENTS
# =========================

class PaymentListCreateView(generics.ListCreateAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]


class PaymentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]