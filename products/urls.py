from django.urls import path
from . import views

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("search-suggestions/", views.ajax_search_suggestions, name="ajax_search_suggestions"),
    path("category/<slug:category_slug>/", views.product_list, name="product_list_by_category"),
    path("<slug:slug>/review/", views.submit_review, name="submit_review"),
    path("<slug:slug>/", views.product_detail, name="product_detail"),
]
