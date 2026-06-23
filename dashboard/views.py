from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from datetime import timedelta

from orders.models import Order
from products.models import Category, Product, ProductImage

from .decorators import staff_required
from .forms import CategoryForm, OrderStatusForm, ProductForm, ProductImageForm


@staff_required
def dashboard_home(request):
    """Staff dashboard landing page with key business statistics."""
    total_users = User.objects.filter(is_staff=False).count()
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    revenue = Order.objects.exclude(status=Order.Status.CANCELLED).aggregate(total=Sum("total"))["total"] or 0

    low_stock_products = Product.objects.filter(stock_quantity__lt=10, stock_quantity__gt=0, is_active=True).order_by("stock_quantity")[:5]
    out_of_stock_products = Product.objects.filter(stock_quantity=0, is_active=True).count()

    recent_orders = Order.objects.select_related("user").order_by("-created_at")[:8]

    orders_by_status = Order.objects.values("status").annotate(count=Count("id")).order_by("status")

    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_revenue = Order.objects.filter(
        created_at__gte=thirty_days_ago
    ).exclude(status=Order.Status.CANCELLED).aggregate(total=Sum("total"))["total"] or 0

    context = {
        "total_users": total_users,
        "total_products": total_products,
        "total_orders": total_orders,
        "revenue": revenue,
        "recent_revenue": recent_revenue,
        "low_stock_products": low_stock_products,
        "out_of_stock_count": out_of_stock_products,
        "recent_orders": recent_orders,
        "orders_by_status": orders_by_status,
    }
    return render(request, "dashboard/dashboard_home.html", context)


# ---------------------------------------------------------------------------
# Product management
# ---------------------------------------------------------------------------
@staff_required
def product_list(request):
    products = Product.objects.select_related("category", "brand").order_by("-date_added")
    query = request.GET.get("q", "")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(sku__icontains=query))

    paginator = Paginator(products, 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/product_list.html", {"page_obj": page_obj, "query": query})


@staff_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        image_form = ProductImageForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            if request.FILES.get("image"):
                if image_form.is_valid():
                    image = image_form.save(commit=False)
                    image.product = product
                    image.is_primary = True
                    image.save()
            messages.success(request, f'Product "{product.name}" created successfully.')
            return redirect("dashboard:product_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = ProductForm()
        image_form = ProductImageForm()
    return render(request, "dashboard/product_form.html", {"form": form, "image_form": image_form, "is_edit": False})


@staff_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        image_form = ProductImageForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            if request.FILES.get("image"):
                if image_form.is_valid():
                    image = image_form.save(commit=False)
                    image.product = product
                    image.save()
            messages.success(request, f'Product "{product.name}" updated successfully.')
            return redirect("dashboard:product_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = ProductForm(instance=product)
        image_form = ProductImageForm()
    return render(request, "dashboard/product_form.html", {
        "form": form, "image_form": image_form, "is_edit": True, "product": product,
    })


@staff_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f'Product "{name}" deleted.')
        return redirect("dashboard:product_list")
    return render(request, "dashboard/product_confirm_delete.html", {"product": product})


@staff_required
def product_image_delete(request, pk):
    image = get_object_or_404(ProductImage, pk=pk)
    product_pk = image.product_id
    if request.method == "POST":
        image.delete()
        messages.success(request, "Image removed.")
    return redirect("dashboard:product_update", pk=product_pk)


# ---------------------------------------------------------------------------
# Category management
# ---------------------------------------------------------------------------
@staff_required
def category_list(request):
    categories = Category.objects.annotate(product_count=Count("products")).order_by("name")
    return render(request, "dashboard/category_list.html", {"categories": categories})


@staff_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created successfully.")
            return redirect("dashboard:category_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = CategoryForm()
    return render(request, "dashboard/category_form.html", {"form": form, "is_edit": False})


@staff_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated successfully.")
            return redirect("dashboard:category_list")
        messages.error(request, "Please correct the errors below.")
    else:
        form = CategoryForm(instance=category)
    return render(request, "dashboard/category_form.html", {"form": form, "is_edit": True, "category": category})


@staff_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        if category.products.exists():
            messages.error(request, "Cannot delete a category that still has products. Reassign or remove those products first.")
        else:
            category.delete()
            messages.success(request, "Category deleted.")
        return redirect("dashboard:category_list")
    return render(request, "dashboard/category_confirm_delete.html", {"category": category})


# ---------------------------------------------------------------------------
# Order management
# ---------------------------------------------------------------------------
@staff_required
def order_list(request):
    orders = Order.objects.select_related("user").order_by("-created_at")
    status_filter = request.GET.get("status", "")
    if status_filter:
        orders = orders.filter(status=status_filter)

    paginator = Paginator(orders, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/order_list.html", {
        "page_obj": page_obj, "status_filter": status_filter, "status_choices": Order.Status.choices,
    })


@staff_required
def order_update(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    if request.method == "POST":
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f"Order {order.order_number} updated.")
            return redirect("dashboard:order_list")
    else:
        form = OrderStatusForm(instance=order)
    return render(request, "dashboard/order_detail.html", {"order": order, "form": form})


# ---------------------------------------------------------------------------
# Customer management (read-only)
# ---------------------------------------------------------------------------
@staff_required
def customer_list(request):
    customers = User.objects.filter(is_staff=False).annotate(order_count=Count("orders")).order_by("-date_joined")
    paginator = Paginator(customers, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "dashboard/customer_list.html", {"page_obj": page_obj})
