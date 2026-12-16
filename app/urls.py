
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    # Authentication
    RegisterView,
    LoginView,
    MeView,

    # Tables
    TableListCreateView,
    TableDetailView,

    # Menu
    MenuItemListCreateView,
    MenuItemDetailView,

    # Orders
    OrderListCreateView,
    OrderDetailView,
    OrderStatusUpdateView,

    # Order Items
    OrderItemListCreateView,
    OrderItemDetailView,

    # Payments
    PaymentListCreateView,
    PaymentDetailView,
)


urlpatterns = [

    # =========================
    # AUTHENTICATION
    # =========================

    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),


    # =========================
    # TABLES
    # =========================

    path("tables/", TableListCreateView.as_view(), name="table-list-create"),
    path("tables/<int:pk>/", TableDetailView.as_view(), name="table-detail"),


    # =========================
    # MENU
    # =========================

    path("menu/", MenuItemListCreateView.as_view(), name="menu-list-create"),
    path("menu/<int:pk>/", MenuItemDetailView.as_view(), name="menu-detail"),


    # =========================
    # ORDERS
    # =========================

    # Create an order and list orders
    path("orders/", OrderListCreateView.as_view(), name="order-list-create"),

    # Retrieve individual order
    path("orders/<int:pk>/", OrderDetailView.as_view(), name="order-detail"),

    # Update order status (staff and manager)
    path(
        "orders/<int:pk>/status/",
        OrderStatusUpdateView.as_view(),
        name="order-status-update"
    ),


    # =========================
    # ORDER ITEMS
    # =========================

    path("order-items/", OrderItemListCreateView.as_view(), name="order-item-list"),
    path("order-items/<int:pk>/", OrderItemDetailView.as_view(), name="order-item-detail"),


    # =========================
    # PAYMENTS
    # =========================

    path("payments/", PaymentListCreateView.as_view(), name="payment-list"),
    path("payments/<int:pk>/", PaymentDetailView.as_view(), name="payment-detail"),

]
