from decimal import Decimal

from django.conf import settings
from django.db import models

from products.models import Product


class Cart(models.Model):
    """One persistent cart per logged-in user."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart #{self.id} ({self.user.username})"

    @property
    def items_qs(self):
        return self.items.select_related("product")

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items_qs)

    @property
    def subtotal(self):
        return sum((item.line_total for item in self.items_qs), Decimal("0.00"))

    @property
    def tax(self):
        return (self.subtotal * Decimal(str(settings.TAX_RATE))).quantize(Decimal("0.01"))

    @property
    def shipping_cost(self):
        if self.subtotal == 0 or self.subtotal >= Decimal(str(settings.FREE_SHIPPING_THRESHOLD)):
            return Decimal("0.00")
        return Decimal(str(settings.SHIPPING_FLAT_RATE))

    @property
    def total(self):
        return self.subtotal + self.tax + self.shipping_cost


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("cart", "product")
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def unit_price(self):
        return self.product.current_price

    @property
    def line_total(self):
        return self.unit_price * self.quantity
