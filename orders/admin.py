from django.contrib import admin
from .models import Order, OrderItem, ShippingAddress


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "price", "quantity", "line_total")

    def line_total(self, obj):
        return obj.line_total


class ShippingAddressInline(admin.StackedInline):
    model = ShippingAddress
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number", "user", "status", "payment_method", "is_paid",
        "total", "item_count", "created_at",
    )
    list_filter = ("status", "payment_method", "is_paid", "created_at")
    search_fields = ("order_number", "user__username", "user__email")
    list_editable = ("status", "is_paid")
    readonly_fields = ("order_number", "subtotal", "tax", "shipping_cost", "total", "created_at", "updated_at")
    inlines = [ShippingAddressInline, OrderItemInline]
    date_hierarchy = "created_at"

    def item_count(self, obj):
        return obj.item_count
    item_count.short_description = "Items"
