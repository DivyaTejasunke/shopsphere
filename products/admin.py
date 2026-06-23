from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Brand, Product, ProductImage, Review


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "product_count", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name", "category", "brand", "price", "discount_price",
        "stock_quantity", "stock_status", "is_active", "is_featured", "date_added",
    )
    list_filter = ("category", "brand", "is_active", "is_featured", "date_added")
    search_fields = ("name", "description", "sku")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("price", "stock_quantity", "is_active", "is_featured")
    inlines = [ProductImageInline]
    readonly_fields = ("view_count", "purchase_count", "date_added", "date_updated")
    fieldsets = (
        ("Basic Information", {
            "fields": ("name", "slug", "category", "brand", "sku")
        }),
        ("Description", {
            "fields": ("short_description", "description")
        }),
        ("Pricing & Inventory", {
            "fields": ("price", "discount_price", "stock_quantity")
        }),
        ("Status", {
            "fields": ("is_active", "is_featured")
        }),
        ("Statistics", {
            "fields": ("view_count", "purchase_count", "date_added", "date_updated"),
            "classes": ("collapse",),
        }),
    )

    def stock_status(self, obj):
        if obj.stock_quantity == 0:
            color, label = "red", "Out of stock"
        elif obj.stock_quantity < 10:
            color, label = "orange", "Low stock"
        else:
            color, label = "green", "In stock"
        return format_html('<span style="color:{};font-weight:600;">{}</span>', color, label)
    stock_status.short_description = "Stock status"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_verified_purchase", "created_at")
    list_filter = ("rating", "is_verified_purchase", "created_at")
    search_fields = ("product__name", "user__username", "comment")
