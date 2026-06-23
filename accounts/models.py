from django.conf import settings
from django.db import models


class Profile(models.Model):
    """
    Extends Django's built-in User model (composition, not replacement) with
    e-commerce specific fields. Keeping auth.User as the source of truth for
    authentication means we get battle-tested password hashing (PBKDF2 by
    default), permissions, and admin integration for free.

    Role-based access is handled via the built-in `is_staff` / `is_superuser`
    flags: staff/superusers get access to the custom dashboard and Django
    admin, regular users are "Customers".
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone_number = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)

    # Default shipping address, pre-fills the checkout form
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True, default="United States")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def is_admin(self):
        return self.user.is_staff or self.user.is_superuser

    @property
    def full_address(self):
        parts = [self.address_line1, self.address_line2, self.city, self.state, self.postal_code, self.country]
        return ", ".join(p for p in parts if p)
