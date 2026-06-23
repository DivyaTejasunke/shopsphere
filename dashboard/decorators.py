from django.contrib.auth.decorators import login_required, user_passes_test


def staff_required(view_func):
    """
    Role-based access control: only staff/admin accounts may reach the
    custom dashboard. Combines login_required (must be authenticated) with
    a staff-status check (must have the Admin role), redirecting regular
    Customers to the login page rather than exposing a 403 with details.
    """
    decorated = user_passes_test(lambda u: u.is_authenticated and u.is_staff, login_url="accounts:login")
    return login_required(decorated(view_func))
