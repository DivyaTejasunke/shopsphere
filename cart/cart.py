"""
Cart abstraction layer.

Design goal: views and templates should not need to know or care whether
the shopper is logged in or browsing as a guest. This class exposes one
consistent API (`add`, `remove`, `update_quantity`, iteration, totals)
backed by:

- a `cart.models.Cart` / `CartItem` row pair in the database for
  authenticated users (durable -- survives across devices/sessions), or
- the Django session for anonymous users (ephemeral, no account needed).

When an anonymous shopper logs in, `merge_session_cart_into_db()` is
called (see accounts views / signals hook) to fold their session cart
into their persistent database cart so nothing is lost.
"""
from decimal import Decimal

from django.conf import settings

from products.models import Product

from .models import Cart as DBCart
from .models import CartItem

SESSION_CART_KEY = "cart"


class _Line:
    """A uniform "cart line" object so templates can treat DB-backed and
    session-backed items identically: {{ line.product }}, {{ line.quantity }},
    {{ line.line_total }}."""

    def __init__(self, product, quantity):
        self.product = product
        self.quantity = quantity

    @property
    def unit_price(self):
        return self.product.current_price

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class Cart:
    def __init__(self, request):
        self.request = request
        self.user = request.user if request.user.is_authenticated else None

        if self.user:
            self.db_cart, _ = DBCart.objects.get_or_create(user=self.user)
            self.session = None
        else:
            self.db_cart = None
            session = request.session.get(SESSION_CART_KEY)
            if session is None:
                session = request.session[SESSION_CART_KEY] = {}
            self.session = session

    # ------------------------------------------------------------------
    # Mutating operations
    # ------------------------------------------------------------------
    def add(self, product: Product, quantity: int = 1, override: bool = False):
        quantity = max(1, int(quantity))
        if self.db_cart is not None:
            item, created = CartItem.objects.get_or_create(cart=self.db_cart, product=product, defaults={"quantity": quantity})
            if not created:
                item.quantity = quantity if override else item.quantity + quantity
                item.save()
        else:
            key = str(product.id)
            current = self.session.get(key, 0)
            self.session[key] = quantity if override else current + quantity
            self._save_session()

    def remove(self, product: Product):
        if self.db_cart is not None:
            CartItem.objects.filter(cart=self.db_cart, product=product).delete()
        else:
            key = str(product.id)
            if key in self.session:
                del self.session[key]
                self._save_session()

    def update_quantity(self, product: Product, quantity: int):
        quantity = int(quantity)
        if quantity <= 0:
            self.remove(product)
            return
        if self.db_cart is not None:
            CartItem.objects.filter(cart=self.db_cart, product=product).update(quantity=quantity)
        else:
            self.session[str(product.id)] = quantity
            self._save_session()

    def clear(self):
        if self.db_cart is not None:
            self.db_cart.items.all().delete()
        else:
            self.request.session[SESSION_CART_KEY] = {}
            self._save_session()

    def merge_session_cart_into_db(self, user):
        """Call right after login to fold a guest's session cart into their account cart."""
        session_cart = self.request.session.get(SESSION_CART_KEY, {})
        if not session_cart:
            return
        db_cart, _ = DBCart.objects.get_or_create(user=user)
        for product_id, quantity in session_cart.items():
            try:
                product = Product.objects.get(pk=product_id, is_active=True)
            except Product.DoesNotExist:
                continue
            item, created = CartItem.objects.get_or_create(cart=db_cart, product=product, defaults={"quantity": quantity})
            if not created:
                item.quantity += quantity
                item.save()
        self.request.session[SESSION_CART_KEY] = {}
        self._save_session()

    # ------------------------------------------------------------------
    # Read-only access
    # ------------------------------------------------------------------
    def _save_session(self):
        self.request.session.modified = True

    def __iter__(self):
        if self.db_cart is not None:
            for item in self.db_cart.items.select_related("product"):
                yield _Line(item.product, item.quantity)
        else:
            if not self.session:
                return
            product_ids = self.session.keys()
            products = Product.objects.filter(id__in=product_ids, is_active=True)
            products_by_id = {str(p.id): p for p in products}
            for pid, qty in self.session.items():
                product = products_by_id.get(pid)
                if product:
                    yield _Line(product, qty)

    def __len__(self):
        return sum(line.quantity for line in self)

    @property
    def is_empty(self):
        return len(self) == 0

    @property
    def subtotal(self) -> Decimal:
        return sum((line.line_total for line in self), Decimal("0.00"))

    @property
    def tax(self) -> Decimal:
        return (self.subtotal * Decimal(str(settings.TAX_RATE))).quantize(Decimal("0.01"))

    @property
    def shipping_cost(self) -> Decimal:
        if self.subtotal == 0 or self.subtotal >= Decimal(str(settings.FREE_SHIPPING_THRESHOLD)):
            return Decimal("0.00")
        return Decimal(str(settings.SHIPPING_FLAT_RATE))

    @property
    def total(self) -> Decimal:
        return self.subtotal + self.tax + self.shipping_cost
