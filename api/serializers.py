from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from accounts.models import Profile
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem, ShippingAddress
from products.models import Brand, Category, Product, ProductImage, Review


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = [
            "phone_number", "avatar", "date_of_birth",
            "address_line1", "address_line2", "city", "state", "postal_code", "country",
        ]


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "is_staff", "date_joined", "profile"]
        read_only_fields = ["id", "is_staff", "date_joined"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password", "password2"]

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        if User.objects.filter(email__iexact=attrs["email"]).exists():
            raise serializers.ValidationError({"email": "An account with this email already exists."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)  # Hashed via Django's PBKDF2 hasher, never stored in plaintext
        user.save()
        return user


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "image", "is_active"]


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name", "slug"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "is_primary", "order"]


class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Review
        fields = ["id", "product", "user", "rating", "title", "comment", "is_verified_purchase", "created_at"]
        read_only_fields = ["id", "user", "is_verified_purchase", "created_at"]


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    category = serializers.StringRelatedField()
    brand = serializers.StringRelatedField()
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "category", "brand", "price", "discount_price",
            "current_price", "is_on_sale", "stock_quantity", "in_stock",
            "average_rating", "review_count", "is_featured", "primary_image", "date_added",
        ]

    def get_primary_image(self, obj):
        img = obj.primary_image
        if img:
            request = self.context.get("request")
            url = img.image.url
            return request.build_absolute_uri(url) if request else url
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    average_rating = serializers.FloatField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "description", "short_description", "category", "brand",
            "price", "discount_price", "current_price", "is_on_sale", "discount_percent",
            "stock_quantity", "in_stock", "sku", "is_active", "is_featured",
            "average_rating", "review_count", "images", "reviews", "date_added", "date_updated",
        ]


class ProductWriteSerializer(serializers.ModelSerializer):
    """Used by staff to create/update products via the API."""

    class Meta:
        model = Product
        fields = [
            "name", "description", "short_description", "category", "brand",
            "price", "discount_price", "stock_quantity", "is_active", "is_featured",
        ]


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------
class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_active=True), source="product", write_only=True
    )
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ["id", "product", "product_id", "quantity", "unit_price", "line_total", "added_at"]
        read_only_fields = ["id", "unit_price", "added_at"]


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    tax = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    shipping_cost = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_items = serializers.IntegerField(read_only=True)

    class Meta:
        model = Cart
        fields = ["id", "items", "total_items", "subtotal", "tax", "shipping_cost", "total", "updated_at"]


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
class ShippingAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingAddress
        fields = [
            "full_name", "phone_number", "address_line1", "address_line2",
            "city", "state", "postal_code", "country",
        ]


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "price", "quantity", "line_total"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    shipping_address = ShippingAddressSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "order_number", "status", "status_display", "payment_method", "is_paid",
            "subtotal", "tax", "shipping_cost", "total", "customer_note",
            "items", "shipping_address", "created_at", "updated_at",
        ]
        read_only_fields = ["order_number", "subtotal", "tax", "shipping_cost", "total", "created_at", "updated_at"]


class OrderCreateSerializer(serializers.Serializer):
    """Place an order from the current cart via the API."""
    full_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=20)
    address_line1 = serializers.CharField(max_length=255)
    address_line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=20)
    country = serializers.CharField(max_length=100, default="United States")
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.CREDIT_CARD)
    customer_note = serializers.CharField(required=False, allow_blank=True)
