from django.contrib.auth import login as auth_login
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from cart.cart import Cart as CartHelper
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem, ShippingAddress
from products.models import Brand, Category, Product, Review

from .permissions import IsAdminOrReadOnly, IsOwnerOrReadOnly
from .serializers import (
    BrandSerializer,
    CartSerializer,
    CategorySerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ProductWriteSerializer,
    RegisterSerializer,
    ReviewSerializer,
    UserSerializer,
)


# ---------------------------------------------------------------------------
# Users / Auth
# ---------------------------------------------------------------------------
class RegisterView(generics.CreateAPIView):
    """POST /api/users/register/  -- public registration endpoint."""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        auth_login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/users/me/  -- the logged-in user's own profile."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"


class BrandViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    permission_classes = [IsAdminOrReadOnly]


class ProductViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for products.
    - Anyone can browse (list/retrieve).
    - Only staff can create/update/delete.

    Supports:
      ?search=keyword          (name, description, brand)
      ?category=<slug or id>   (via django-filter)
      ?ordering=price,-price,date_added,-date_added,-purchase_count
    """
    queryset = Product.objects.filter(is_active=True).select_related("category", "brand")
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["category", "brand", "is_featured"]
    search_fields = ["name", "description", "brand__name"]
    ordering_fields = ["price", "date_added", "purchase_count", "name"]
    lookup_field = "slug"

    def get_serializer_class(self):
        if self.action == "list":
            return ProductListSerializer
        if self.action in ("create", "update", "partial_update"):
            return ProductWriteSerializer
        return ProductDetailSerializer

    def get_serializer_context(self):
        return {"request": self.request}


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        qs = Review.objects.select_related("user", "product")
        product_slug = self.request.query_params.get("product")
        if product_slug:
            qs = qs.filter(product__slug=product_slug)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# ---------------------------------------------------------------------------
# Cart  (authenticated users only -- mirrors the DB-backed cart used by the
# website itself; see cart.cart.Cart for the session-based guest version)
# ---------------------------------------------------------------------------
class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def _get_cart(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    def list(self, request):
        cart = self._get_cart(request)
        return Response(CartSerializer(cart).data)

    @action(detail=False, methods=["post"], url_path="add")
    def add_item(self, request):
        cart = self._get_cart(request)
        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))
        product = Product.objects.filter(pk=product_id, is_active=True).first()
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        if quantity < 1 or quantity > product.stock_quantity:
            return Response({"detail": f"Only {product.stock_quantity} units available."}, status=status.HTTP_400_BAD_REQUEST)

        item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={"quantity": quantity})
        if not created:
            item.quantity += quantity
            item.save()
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="update")
    def update_item(self, request):
        cart = self._get_cart(request)
        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))
        item = CartItem.objects.filter(cart=cart, product_id=product_id).first()
        if not item:
            return Response({"detail": "Item not in cart."}, status=status.HTTP_404_NOT_FOUND)
        if quantity <= 0:
            item.delete()
        else:
            item.quantity = quantity
            item.save()
        return Response(CartSerializer(cart).data)

    @action(detail=False, methods=["post"], url_path="remove")
    def remove_item(self, request):
        cart = self._get_cart(request)
        product_id = request.data.get("product_id")
        CartItem.objects.filter(cart=cart, product_id=product_id).delete()
        return Response(CartSerializer(cart).data)

    @action(detail=False, methods=["post"], url_path="clear")
    def clear(self, request):
        cart = self._get_cart(request)
        cart.items.all().delete()
        return Response(CartSerializer(cart).data)


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/orders/        -- list the current user's orders (staff sees all)
    GET /api/orders/{id}/   -- order detail
    POST /api/orders/place/ -- place an order from the current cart
    """
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "order_number"

    def get_queryset(self):
        qs = Order.objects.prefetch_related("items", "shipping_address")
        if self.request.user.is_staff:
            return qs.all()
        return qs.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="place")
    def place_order(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        if not cart.items.exists():
            return Response({"detail": "Your cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        out_of_stock = [i.product.name for i in cart.items.all() if i.quantity > i.product.stock_quantity]
        if out_of_stock:
            return Response(
                {"detail": f"Insufficient stock for: {', '.join(out_of_stock)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            order = Order.objects.create(
                user=request.user,
                payment_method=data["payment_method"],
                customer_note=data.get("customer_note", ""),
                subtotal=cart.subtotal,
                tax=cart.tax,
                shipping_cost=cart.shipping_cost,
                total=cart.total,
            )
            ShippingAddress.objects.create(
                order=order,
                full_name=data["full_name"],
                phone_number=data["phone_number"],
                address_line1=data["address_line1"],
                address_line2=data.get("address_line2", ""),
                city=data["city"],
                state=data["state"],
                postal_code=data["postal_code"],
                country=data.get("country", "United States"),
            )
            for item in cart.items.all():
                OrderItem.objects.create(
                    order=order, product=item.product, product_name=item.product.name,
                    price=item.unit_price, quantity=item.quantity,
                )
                Product.objects.filter(pk=item.product.pk).update(
                    stock_quantity=item.product.stock_quantity - item.quantity,
                    purchase_count=item.product.purchase_count + item.quantity,
                )
            cart.items.all().delete()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
