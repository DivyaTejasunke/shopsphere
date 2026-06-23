from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ReviewForm
from .models import Brand, Category, Product

RECENTLY_VIEWED_SESSION_KEY = "recently_viewed_products"
RECENTLY_VIEWED_MAX = 8


def product_list(request, category_slug=None):
    """
    Product catalog listing with:
    - search (by name/description/brand)
    - category filter (via URL or query param)
    - brand filter
    - price range filter
    - sorting (price, popularity, newest)
    - pagination
    """
    products = Product.objects.filter(is_active=True).select_related("category", "brand")

    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        products = products.filter(category=category)

    # Search
    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(brand__name__icontains=query)
        )

    # Category filter via querystring (used on the "all products" page)
    category_param = request.GET.get("category")
    if category_param and not category:
        category = Category.objects.filter(slug=category_param, is_active=True).first()
        if category:
            products = products.filter(category=category)

    # Brand filter
    brand_slug = request.GET.get("brand")
    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    # Price range
    min_price = request.GET.get("min_price")
    max_price = request.GET.get("max_price")
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    # In-stock only
    if request.GET.get("in_stock") == "1":
        products = products.filter(stock_quantity__gt=0)

    # Sorting
    sort = request.GET.get("sort", "newest")
    sort_map = {
        "newest": "-date_added",
        "oldest": "date_added",
        "price_asc": "price",
        "price_desc": "-price",
        "popularity": "-purchase_count",
        "name_asc": "name",
    }
    products = products.order_by(sort_map.get(sort, "-date_added"))

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "category": category,
        "categories": Category.objects.filter(is_active=True),
        "brands": Brand.objects.all(),
        "query": query,
        "sort": sort,
        "total_results": paginator.count,
        "querystring": _querystring_without_page(request),
    }
    return render(request, "products/product_list.html", context)


def _querystring_without_page(request):
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category", "brand").prefetch_related("images", "reviews__user"),
        slug=slug, is_active=True,
    )

    # Increment view count (simple, good enough for a non-distributed app)
    Product.objects.filter(pk=product.pk).update(view_count=product.view_count + 1)

    # Track "recently viewed" in the session
    recently_viewed = request.session.get(RECENTLY_VIEWED_SESSION_KEY, [])
    recently_viewed = [pid for pid in recently_viewed if pid != product.id]
    recently_viewed.insert(0, product.id)
    request.session[RECENTLY_VIEWED_SESSION_KEY] = recently_viewed[:RECENTLY_VIEWED_MAX]

    # Related products: same category, excluding current
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)[:4]
    )

    # Recently viewed (excluding current product), preserving order
    viewed_ids = [pid for pid in recently_viewed if pid != product.id][:4]
    recently_viewed_products = []
    if viewed_ids:
        products_by_id = Product.objects.in_bulk(viewed_ids)
        recently_viewed_products = [products_by_id[pid] for pid in viewed_ids if pid in products_by_id]

    user_review = None
    if request.user.is_authenticated:
        user_review = product.reviews.filter(user=request.user).first()

    review_form = ReviewForm(instance=user_review)

    context = {
        "product": product,
        "related_products": related_products,
        "recently_viewed_products": recently_viewed_products,
        "reviews": product.reviews.select_related("user").all(),
        "review_form": review_form,
        "user_review": user_review,
        "rating_range": range(1, 6),
    }
    return render(request, "products/product_detail.html", context)


@login_required
def submit_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    existing_review = product.reviews.filter(user=request.user).first()

    if request.method == "POST":
        form = ReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()
            messages.success(request, "Thank you! Your review has been submitted.")
        else:
            messages.error(request, "Please correct the errors in your review.")
    return redirect("products:product_detail", slug=slug)


def ajax_search_suggestions(request):
    """Lightweight JSON endpoint that powers the navbar live-search dropdown."""
    query = request.GET.get("q", "").strip()
    results = []
    if len(query) >= 2:
        products = Product.objects.filter(
            Q(name__icontains=query) & Q(is_active=True)
        ).select_related("category")[:6]
        results = [
            {
                "name": p.name,
                "url": p.get_absolute_url(),
                "price": str(p.current_price),
                "category": p.category.name,
                "image": p.primary_image.image.url if p.primary_image else "",
            }
            for p in products
        ]
    return JsonResponse({"results": results})
