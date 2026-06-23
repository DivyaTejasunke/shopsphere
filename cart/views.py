from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from products.models import Product

from .cart import Cart


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/cart_detail.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    cart = Cart(request)
    quantity = int(request.POST.get("quantity", 1))

    if quantity < 1:
        messages.error(request, "Quantity must be at least 1.")
        return redirect(request.META.get("HTTP_REFERER", "products:product_list"))

    if product.stock_quantity < quantity:
        messages.error(request, f"Sorry, only {product.stock_quantity} units of {product.name} are in stock.")
        return redirect(request.META.get("HTTP_REFERER", "products:product_list"))

    cart.add(product, quantity=quantity)
    messages.success(request, f"Added {product.name} to your cart.")

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "cart_count": len(cart)})

    return redirect(request.POST.get("next") or "cart:cart_detail")


@require_POST
def cart_remove(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = Cart(request)
    cart.remove(product)
    messages.info(request, f"Removed {product.name} from your cart.")

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "cart_count": len(cart), "subtotal": str(cart.subtotal), "total": str(cart.total)})

    return redirect("cart:cart_detail")


@require_POST
def cart_update(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = Cart(request)
    quantity = int(request.POST.get("quantity", 1))

    if quantity > product.stock_quantity:
        messages.error(request, f"Only {product.stock_quantity} units of {product.name} are available.")
        quantity = product.stock_quantity

    cart.update_quantity(product, quantity)

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({
            "success": True,
            "cart_count": len(cart),
            "subtotal": str(cart.subtotal),
            "tax": str(cart.tax),
            "shipping": str(cart.shipping_cost),
            "total": str(cart.total),
        })

    return redirect("cart:cart_detail")


@require_POST
def cart_clear(request):
    Cart(request).clear()
    messages.info(request, "Your cart has been cleared.")
    return redirect("cart:cart_detail")
