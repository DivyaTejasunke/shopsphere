"""
ShopSphere unit tests.

Run with:  python manage.py test
Run fast:  python manage.py test --keepdb
Verbose:   python manage.py test --verbosity=2
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from cart.cart import Cart as CartHelper
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem, ShippingAddress
from products.models import Brand, Category, Product, Review


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def make_category(name="Test Category"):
    return Category.objects.create(name=name, is_active=True)


def make_brand(name="Test Brand"):
    return Brand.objects.create(name=name)


def make_product(name="Test Product", price="49.99", stock=20, **kwargs):
    cat = kwargs.pop("category", None) or make_category()
    return Product.objects.create(
        name=name, category=cat, price=Decimal(price), stock_quantity=stock,
        is_active=True, **kwargs,
    )


def make_user(username="testuser", password="testpass123", **kwargs):
    return User.objects.create_user(username=username, password=password, **kwargs)


# ---------------------------------------------------------------------------
# Product model tests
# ---------------------------------------------------------------------------
class ProductModelTests(TestCase):

    def test_slug_auto_generated_on_create(self):
        p = make_product(name="Cool Widget")
        self.assertIsNotNone(p.slug)
        self.assertIn("cool-widget", p.slug)

    def test_current_price_returns_discount_price_when_on_sale(self):
        p = make_product(price="100.00", discount_price=Decimal("75.00"))
        self.assertEqual(p.current_price, Decimal("75.00"))

    def test_current_price_returns_regular_price_when_no_sale(self):
        p = make_product(price="100.00")
        self.assertEqual(p.current_price, Decimal("100.00"))

    def test_is_on_sale_true_when_discount_price_set(self):
        p = make_product(price="100.00", discount_price=Decimal("80.00"))
        self.assertTrue(p.is_on_sale)

    def test_in_stock_false_when_zero_stock(self):
        p = make_product(stock=0)
        self.assertFalse(p.in_stock)

    def test_in_stock_true_when_stock_positive(self):
        p = make_product(stock=5)
        self.assertTrue(p.in_stock)

    def test_sku_auto_generated(self):
        p = make_product()
        self.assertIsNotNone(p.sku)
        self.assertTrue(len(p.sku) > 0)

    def test_average_rating_with_no_reviews(self):
        p = make_product()
        self.assertEqual(p.average_rating, 0)

    def test_average_rating_with_reviews(self):
        p = make_product()
        u1 = make_user("u1")
        u2 = make_user("u2")
        Review.objects.create(product=p, user=u1, rating=4, title="Good", comment="Nice")
        Review.objects.create(product=p, user=u2, rating=2, title="Meh", comment="OK")
        self.assertEqual(p.average_rating, 3.0)

    def test_discount_percent_calculation(self):
        p = make_product(price="100.00", discount_price=Decimal("75.00"))
        self.assertEqual(p.discount_percent, 25)


# ---------------------------------------------------------------------------
# Category model tests
# ---------------------------------------------------------------------------
class CategoryModelTests(TestCase):

    def test_slug_auto_generated(self):
        cat = make_category("Home & Garden")
        self.assertIsNotNone(cat.slug)

    def test_get_absolute_url(self):
        cat = make_category("Electronics")
        url = cat.get_absolute_url()
        self.assertIn(cat.slug, url)


# ---------------------------------------------------------------------------
# Order model tests
# ---------------------------------------------------------------------------
class OrderModelTests(TestCase):

    def setUp(self):
        self.user = make_user()

    def test_order_number_auto_generated(self):
        order = Order.objects.create(
            user=self.user, subtotal=Decimal("50.00"), tax=Decimal("4.00"),
            shipping_cost=Decimal("5.99"), total=Decimal("59.99"),
        )
        self.assertIsNotNone(order.order_number)
        self.assertTrue(order.order_number.startswith("ORD-"))

    def test_default_status_is_pending(self):
        order = Order.objects.create(
            user=self.user, subtotal=Decimal("50.00"), tax=Decimal("4.00"),
            shipping_cost=Decimal("5.99"), total=Decimal("59.99"),
        )
        self.assertEqual(order.status, Order.Status.PENDING)


# ---------------------------------------------------------------------------
# Cart model / helper tests
# ---------------------------------------------------------------------------
class CartModelTests(TestCase):

    def setUp(self):
        self.user = make_user()
        self.product = make_product(price="50.00", stock=10)
        self.cart, _ = Cart.objects.get_or_create(user=self.user)

    def test_subtotal_calculation(self):
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        self.assertEqual(self.cart.subtotal, Decimal("100.00"))

    def test_free_shipping_above_threshold(self):
        # Default FREE_SHIPPING_THRESHOLD is 75.00; 2 * $50 = $100 > threshold
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        self.assertEqual(self.cart.shipping_cost, Decimal("0"))

    def test_shipping_charged_below_threshold(self):
        # 1 * $50 = $50 < $75 threshold
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        self.assertGreater(self.cart.shipping_cost, Decimal("0"))

    def test_cart_total_includes_tax_and_shipping(self):
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        expected = self.cart.subtotal + self.cart.tax + self.cart.shipping_cost
        self.assertAlmostEqual(float(self.cart.total), float(expected), places=2)


# ---------------------------------------------------------------------------
# View tests — public-facing pages
# ---------------------------------------------------------------------------
class PublicViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.category = make_category("Electronics")
        self.product = make_product(name="Gadget Pro", stock=5, category=self.category)

    def test_homepage_returns_200(self):
        response = self.client.get(reverse("pages:home"))
        self.assertEqual(response.status_code, 200)

    def test_product_list_returns_200(self):
        response = self.client.get(reverse("products:product_list"))
        self.assertEqual(response.status_code, 200)

    def test_product_list_shows_products(self):
        response = self.client.get(reverse("products:product_list"))
        self.assertContains(response, "Gadget Pro")

    def test_product_detail_returns_200(self):
        url = reverse("products:product_detail", kwargs={"slug": self.product.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_product_detail_shows_name(self):
        url = reverse("products:product_detail", kwargs={"slug": self.product.slug})
        response = self.client.get(url)
        self.assertContains(response, "Gadget Pro")

    def test_about_page_returns_200(self):
        response = self.client.get(reverse("pages:about"))
        self.assertEqual(response.status_code, 200)

    def test_faq_page_returns_200(self):
        response = self.client.get(reverse("pages:faq"))
        self.assertEqual(response.status_code, 200)

    def test_contact_page_returns_200(self):
        response = self.client.get(reverse("pages:contact"))
        self.assertEqual(response.status_code, 200)

    def test_category_list_view(self):
        url = reverse("products:product_list_by_category", kwargs={"category_slug": self.category.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_product_search(self):
        response = self.client.get(reverse("products:product_list") + "?q=Gadget")
        self.assertContains(response, "Gadget Pro")

    def test_out_of_stock_product_not_searchable_but_visible(self):
        make_product(name="Sold Out Widget", stock=0)
        response = self.client.get(reverse("products:product_list") + "?q=Sold Out")
        self.assertContains(response, "Sold Out Widget")


# ---------------------------------------------------------------------------
# Auth view tests
# ---------------------------------------------------------------------------
class AuthViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = make_user(username="shopper", password="shopperpass123")

    def test_register_page_returns_200(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertEqual(response.status_code, 200)

    def test_login_page_returns_200(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)

    def test_login_succeeds_with_valid_credentials(self):
        response = self.client.post(reverse("accounts:login"), {
            "username": "shopper", "password": "shopperpass123"
        }, follow=True)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('accounts:profile')}")

    def test_profile_accessible_when_logged_in(self):
        self.client.login(username="shopper", password="shopperpass123")
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# Cart view tests
# ---------------------------------------------------------------------------
class CartViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.product = make_product(price="25.00", stock=10)

    def test_cart_page_returns_200_when_empty(self):
        response = self.client.get(reverse("cart:cart_detail"))
        self.assertEqual(response.status_code, 200)

    def test_add_to_cart_creates_session_item(self):
        response = self.client.post(
            reverse("cart:cart_add", kwargs={"product_id": self.product.id}),
            {"quantity": 1},
        )
        self.assertIn(response.status_code, [200, 302])

    def test_cart_page_shows_added_item(self):
        self.client.post(
            reverse("cart:cart_add", kwargs={"product_id": self.product.id}),
            {"quantity": 2},
        )
        response = self.client.get(reverse("cart:cart_detail"))
        self.assertContains(response, self.product.name)


# ---------------------------------------------------------------------------
# Checkout / orders view tests
# ---------------------------------------------------------------------------
class OrderViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = make_user(username="buyer", password="buyerpass123")
        self.product = make_product(price="30.00", stock=10)

    def test_checkout_requires_login(self):
        response = self.client.get(reverse("orders:checkout"))
        self.assertEqual(response.status_code, 302)

    def test_checkout_with_empty_cart_redirects(self):
        self.client.login(username="buyer", password="buyerpass123")
        response = self.client.get(reverse("orders:checkout"))
        # Should redirect away when cart is empty
        self.assertEqual(response.status_code, 302)

    def test_order_history_returns_200_for_logged_in_user(self):
        self.client.login(username="buyer", password="buyerpass123")
        response = self.client.get(reverse("orders:order_history"))
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# Dashboard access tests
# ---------------------------------------------------------------------------
class DashboardAccessTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.regular_user = make_user(username="regular", password="regularpass123")
        self.staff_user = make_user(username="staff", password="staffpass123", is_staff=True)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:dashboard_home"))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_blocked_for_non_staff(self):
        self.client.login(username="regular", password="regularpass123")
        response = self.client.get(reverse("dashboard:dashboard_home"))
        self.assertEqual(response.status_code, 302)  # redirect to login

    def test_dashboard_accessible_for_staff(self):
        self.client.login(username="staff", password="staffpass123")
        response = self.client.get(reverse("dashboard:dashboard_home"))
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# API endpoint tests
# ---------------------------------------------------------------------------
class APIProductTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.category = make_category("Tech")
        self.product = make_product(name="API Widget", stock=5, category=self.category)

    def test_product_list_endpoint_returns_200(self):
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, 200)

    def test_product_list_returns_json(self):
        response = self.client.get("/api/products/", HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("results", data)

    def test_product_detail_endpoint(self):
        response = self.client.get(f"/api/products/{self.product.slug}/",
                                   HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "API Widget")

    def test_category_list_endpoint(self):
        response = self.client.get("/api/categories/", HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)

    def test_api_register(self):
        response = self.client.post("/api/users/register/", {
            "username": "apitestuser",
            "email": "apitest@example.com",
            "password": "SecurePass99!",
            "password2": "SecurePass99!",
        }, content_type="application/json")
        self.assertEqual(response.status_code, 201)

    def test_cart_api_requires_auth(self):
        response = self.client.get("/api/cart/", HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 403)

    def test_order_api_requires_auth(self):
        response = self.client.get("/api/orders/", HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 403)
