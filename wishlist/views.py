from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from products.models import Product

from .models import Wishlist, WishlistItem


@login_required
def wishlist_detail(request):
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    items = wishlist.items.select_related("product").all()
    return render(request, "wishlist/wishlist_detail.html", {"items": items})


@login_required
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    item, created = WishlistItem.objects.get_or_create(wishlist=wishlist, product=product)

    if not created:
        item.delete()
        in_wishlist = False
        messages.info(request, f"Removed {product.name} from your wishlist.")
    else:
        in_wishlist = True
        messages.success(request, f"Added {product.name} to your wishlist.")

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "in_wishlist": in_wishlist})

    return redirect(request.META.get("HTTP_REFERER", "products:product_list"))
