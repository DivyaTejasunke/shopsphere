from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.cart import Cart
from products.models import Product

from .forms import CheckoutForm
from .models import Order, OrderItem, ShippingAddress


@login_required
def checkout(request):
    cart = Cart(request)

    if cart.is_empty:
        messages.warning(request, "Your cart is empty. Add some products before checking out.")
        return redirect("products:product_list")

    # Pre-fill the form with the user's saved profile address, if any
    profile = request.user.profile
    initial = {
        "full_name": request.user.get_full_name() or request.user.username,
        "phone_number": profile.phone_number,
        "address_line1": profile.address_line1,
        "address_line2": profile.address_line2,
        "city": profile.city,
        "state": profile.state,
        "postal_code": profile.postal_code,
        "country": profile.country or "United States",
    }

    if request.method == "POST":
        form = CheckoutForm(request.POST, initial=initial)
        if form.is_valid():
            # Re-validate stock right before placing the order to avoid
            # race conditions / stale cart state.
            out_of_stock = []
            for line in cart:
                if line.product.stock_quantity < line.quantity:
                    out_of_stock.append(line.product.name)

            if out_of_stock:
                messages.error(
                    request,
                    "Some items in your cart are no longer available in the requested "
                    f"quantity: {', '.join(out_of_stock)}. Please update your cart.",
                )
                return redirect("cart:cart_detail")

            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    payment_method=form.cleaned_data["payment_method"],
                    customer_note=form.cleaned_data.get("customer_note", ""),
                    subtotal=cart.subtotal,
                    tax=cart.tax,
                    shipping_cost=cart.shipping_cost,
                    total=cart.total,
                )

                ShippingAddress.objects.create(
                    order=order,
                    full_name=form.cleaned_data["full_name"],
                    phone_number=form.cleaned_data["phone_number"],
                    address_line1=form.cleaned_data["address_line1"],
                    address_line2=form.cleaned_data["address_line2"],
                    city=form.cleaned_data["city"],
                    state=form.cleaned_data["state"],
                    postal_code=form.cleaned_data["postal_code"],
                    country=form.cleaned_data["country"],
                )

                for line in cart:
                    OrderItem.objects.create(
                        order=order,
                        product=line.product,
                        product_name=line.product.name,
                        price=line.unit_price,
                        quantity=line.quantity,
                    )
                    # Decrement stock & track popularity for "sort by popularity"
                    Product.objects.filter(pk=line.product.pk).update(
                        stock_quantity=line.product.stock_quantity - line.quantity,
                        purchase_count=line.product.purchase_count + line.quantity,
                    )

                cart.clear()

            messages.success(request, f"Order {order.order_number} placed successfully!")
            return redirect("orders:order_confirmation", order_number=order.order_number)
        messages.error(request, "Please correct the errors below.")
    else:
        form = CheckoutForm(initial=initial)

    context = {"form": form, "cart": cart}
    return render(request, "orders/checkout.html", context)


@login_required
def order_confirmation(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, "orders/order_confirmation.html", {"order": order})


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at")
    return render(request, "orders/order_history.html", {"orders": orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product", "shipping_address"),
        order_number=order_number, user=request.user,
    )
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
def order_cancel(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if request.method == "POST":
        if order.status in (Order.Status.PENDING, Order.Status.PROCESSING):
            order.status = Order.Status.CANCELLED
            order.save()
            # Restock items
            for item in order.items.all():
                if item.product:
                    Product.objects.filter(pk=item.product.pk).update(
                        stock_quantity=item.product.stock_quantity + item.quantity
                    )
            messages.success(request, f"Order {order.order_number} has been cancelled.")
        else:
            messages.error(request, "This order can no longer be cancelled.")
    return redirect("orders:order_detail", order_number=order.order_number)
