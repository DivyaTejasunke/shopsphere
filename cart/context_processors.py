from .cart import Cart


def cart_summary(request):
    """Adds `cart` to every template's context so the navbar can show the item badge."""
    try:
        cart = Cart(request)
        return {
            "site_cart": cart,
            "site_cart_count": len(cart),
        }
    except Exception:
        # Defensive: never let a cart issue break page rendering (e.g. during
        # management commands or edge-case requests without a session yet).
        return {"site_cart": None, "site_cart_count": 0}
