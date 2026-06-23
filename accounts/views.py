from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from cart.cart import Cart
from orders.models import Order
from wishlist.models import WishlistItem

from .forms import ProfileUpdateForm, RegisterForm, StyledAuthenticationForm, UserUpdateForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect("pages:home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            Cart(request).merge_session_cart_into_db(user)
            messages.success(request, f"Welcome to ShopSphere, {user.first_name}! Your account has been created.")
            return redirect("pages:home")
        messages.error(request, "Please fix the errors below.")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


class CustomLoginView(LoginView):
    """Thin wrapper around Django's built-in LoginView for styling + messages."""
    template_name = "accounts/login.html"
    authentication_form = StyledAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        Cart(self.request).merge_session_cart_into_db(self.request.user)
        messages.success(self.request, f"Welcome back, {self.request.user.username}!")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Invalid username or password.")
        return super().form_invalid(form)


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out. See you again soon!")
    return redirect("pages:home")


@login_required
def profile_view(request):
    profile = request.user.profile

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
        messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile)

    recent_orders = Order.objects.filter(user=request.user).order_by("-created_at")[:5]
    wishlist_count = WishlistItem.objects.filter(wishlist__user=request.user).count()

    context = {
        "user_form": user_form,
        "profile_form": profile_form,
        "recent_orders": recent_orders,
        "wishlist_count": wishlist_count,
    }
    return render(request, "accounts/profile.html", context)
