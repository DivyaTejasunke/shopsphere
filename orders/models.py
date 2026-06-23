import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from products.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        CREDIT_CARD = "credit_card", "Credit / Debit Card"
        PAYPAL = "paypal", "PayPal"
        CASH_ON_DELIVERY = "cod", "Cash on Delivery"

    order_number = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CREDIT_CARD)
    is_paid = models.BooleanField(default=False)

    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    customer_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["order_number"]), models.Index(fields=["-created_at"])]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self._generate_order_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_order_number():
        """Short, unique, human-friendly order number, e.g. ORD-7F3A9C2E."""
        return f"ORD-{uuid.uuid4().hex[:10].upper()}"

    def get_absolute_url(self):
        return reverse("orders:order_detail", args=[self.order_number])

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    STATUS_PROGRESSION = [Status.PENDING, Status.PROCESSING, Status.SHIPPED, Status.DELIVERED]

    @property
    def status_step(self):
        """Index of the current status in the normal progression, used to draw a progress tracker."""
        try:
            return self.STATUS_PROGRESSION.index(self.status)
        except ValueError:
            return -1  # cancelled


class OrderItem(models.Model):
    """
    Snapshots product name & price at the time of purchase. This is
    deliberate: if a product's price or name changes later, historical
    orders must still show what the customer actually paid.
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name="order_items")
    product_name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"

    @property
    def line_total(self):
        return self.price * self.quantity


class ShippingAddress(models.Model):
    """Delivery details captured at checkout time for a specific order."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shipping_address")

    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=20)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default="United States")

    class Meta:
        verbose_name_plural = "Shipping addresses"

    def __str__(self):
        return f"Shipping for {self.order.order_number}"

    @property
    def full_address(self):
        parts = [self.address_line1, self.address_line2, self.city, self.state, self.postal_code, self.country]
        return ", ".join(p for p in parts if p)
