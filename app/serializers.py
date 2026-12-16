
from rest_framework import serializers
from django.db import transaction

from .models import (
    User,
    Table,
    MenuItem,
    Order,
    OrderItem,
    Payment,
)


# =========================
# USER REGISTRATION
# =========================

class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "first_name",
            "last_name",
        ]

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            role=User.Role.CUSTOMER,
        )


# =========================
# TABLE
# =========================

class TableSerializer(serializers.ModelSerializer):

    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = Table
        fields = [
            "id",
            "table_number",
            "capacity",
            "status",
            "is_mine",
        ]

    def get_is_mine(self, obj):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return Order.objects.filter(
            table=obj,
            customer=request.user,
        ).exclude(
            status__in=[
                Order.Status.COMPLETED,
                Order.Status.CANCELLED,
            ]
        ).exists()


# =========================
# MENU ITEM
# =========================

class MenuItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "name",
            "description",
            "price",
            "category",
            "is_available",
            "image",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]


# =========================
# ORDER ITEM
# =========================

class OrderItemSerializer(serializers.ModelSerializer):

    menu_item_name = serializers.CharField(
        source="menu_item.name",
        read_only=True
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "menu_item",
            "menu_item_name",
            "quantity",
            "price",
        ]

        read_only_fields = [
            "id",
            "price",
            "menu_item_name",
        ]


# =========================
# ORDER ITEM INPUT
# =========================

class OrderCreateItemSerializer(serializers.Serializer):

    menu_item = serializers.PrimaryKeyRelatedField(
        queryset=MenuItem.objects.filter(is_available=True)
    )

    quantity = serializers.IntegerField(
        min_value=1
    )


# =========================
# CREATE ORDER
# =========================

class OrderCreateSerializer(serializers.ModelSerializer):

    items = OrderCreateItemSerializer(
        many=True,
        allow_empty=False
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "table",
            "items",
            "status",
            "total_amount",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "status",
            "total_amount",
            "created_at",
        ]

    def validate_items(self, value):

        menu_item_ids = [
            item["menu_item"].id
            for item in value
        ]

        if len(menu_item_ids) != len(set(menu_item_ids)):
            raise serializers.ValidationError(
                "Duplicate menu items are not allowed. Update the quantity instead."
            )

        return value

    def create(self, validated_data):

        customer = validated_data.pop("customer")
        table_data = validated_data.pop("table")
        items_data = validated_data.pop("items")

        with transaction.atomic():

            # Lock the selected table during order creation
            table = Table.objects.select_for_update().get(
                pk=table_data.pk
            )

            if table.status != Table.Status.AVAILABLE:
                raise serializers.ValidationError({
                    "table": "This table is no longer available."
                })

            # Create the order
            order = Order.objects.create(
                customer=customer,
                table=table
            )

            total_amount = 0

            # Create individual order items
            for item_data in items_data:

                menu_item = MenuItem.objects.select_for_update().get(
                    pk=item_data["menu_item"].pk
                )

                if not menu_item.is_available:
                    raise serializers.ValidationError({
                        "items": f"{menu_item.name} is currently unavailable."
                    })

                quantity = item_data["quantity"]
                price = menu_item.price

                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=quantity,
                    price=price
                )

                total_amount += price * quantity

            # Update total order amount
            order.total_amount = total_amount

            order.save(
                update_fields=[
                    "total_amount",
                    "updated_at"
                ]
            )

            # Mark table as occupied
            table.status = Table.Status.OCCUPIED

            table.save(
                update_fields=["status"]
            )

            return order


# =========================
# ORDER RESPONSE
# =========================

class OrderSerializer(serializers.ModelSerializer):

    items = OrderItemSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "table",
            "customer",
            "status",
            "total_amount",
            "items",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "customer",
            "status",
            "total_amount",
            "created_at",
            "updated_at",
        ]


# =========================
# PAYMENT
# =========================

class PaymentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "amount",
            "method",
            "status",
            "paid_at",
        ]

        read_only_fields = [
            "id",
            "paid_at",
        ]
