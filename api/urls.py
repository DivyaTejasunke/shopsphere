from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"categories", views.CategoryViewSet, basename="api-category")
router.register(r"brands", views.BrandViewSet, basename="api-brand")
router.register(r"products", views.ProductViewSet, basename="api-product")
router.register(r"reviews", views.ReviewViewSet, basename="api-review")
router.register(r"cart", views.CartViewSet, basename="api-cart")
router.register(r"orders", views.OrderViewSet, basename="api-order")

app_name = "api"

urlpatterns = [
    path("users/register/", views.RegisterView.as_view(), name="api-register"),
    path("users/me/", views.MeView.as_view(), name="api-me"),
    path("auth/", include("rest_framework.urls")),  # browsable API login/logout
    path("", include(router.urls)),
]
