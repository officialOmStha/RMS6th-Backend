from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterView,
    LoginView,
    MeView,
    TableListCreateView,
    TableDetailView,
    MenuItemListCreateView,
    MenuItemDetailView,
    OrderListCreateView,
    OrderDetailView,
    OrderItemListCreateView,
    OrderItemDetailView,
    PaymentListCreateView,
    PaymentDetailView,
)


urlpatterns = [

    # Authentication
    path("auth/register/", RegisterView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", MeView.as_view()),

    # Tables
    path("tables/", TableListCreateView.as_view()),
    path("tables/<int:pk>/", TableDetailView.as_view()),

    # Menu
    path("menu/", MenuItemListCreateView.as_view()),
    path("menu/<int:pk>/", MenuItemDetailView.as_view()),

    # Orders
    path("orders/", OrderListCreateView.as_view()),
    path("orders/<int:pk>/", OrderDetailView.as_view()),

    # Order Items
    path("order-items/", OrderItemListCreateView.as_view()),
    path("order-items/<int:pk>/", OrderItemDetailView.as_view()),

    # Payments
    path("payments/", PaymentListCreateView.as_view()),
    path("payments/<int:pk>/", PaymentDetailView.as_view()),
]