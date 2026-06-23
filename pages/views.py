from django.contrib import messages
from django.shortcuts import redirect, render

from products.models import Category, Product

from .forms import ContactForm


def home(request):
    featured_products = Product.objects.filter(is_active=True, is_featured=True)[:8]
    new_arrivals = Product.objects.filter(is_active=True).order_by("-date_added")[:8]
    best_sellers = Product.objects.filter(is_active=True).order_by("-purchase_count")[:8]
    categories = Category.objects.filter(is_active=True)[:6]

    context = {
        "featured_products": featured_products,
        "new_arrivals": new_arrivals,
        "best_sellers": best_sellers,
        "categories": categories,
    }
    return render(request, "pages/home.html", context)


def about(request):
    return render(request, "pages/about.html")


def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thanks for reaching out! Our team will get back to you within 1-2 business days.")
            return redirect("pages:contact")
        messages.error(request, "Please correct the errors below.")
    else:
        form = ContactForm()
    return render(request, "pages/contact.html", {"form": form})


FAQ_ITEMS = [
    {
        "question": "How long does shipping take?",
        "answer": "Standard shipping takes 3-7 business days. Orders over $75 ship free. Expedited options are shown at checkout.",
    },
    {
        "question": "What is your return policy?",
        "answer": "You can return most items within 30 days of delivery for a full refund, as long as they're unused and in original packaging.",
    },
    {
        "question": "How can I track my order?",
        "answer": "Once your order ships, visit 'Order History' in your account to see live status updates: Pending, Processing, Shipped, and Delivered.",
    },
    {
        "question": "Can I cancel or change my order?",
        "answer": "Orders can be cancelled from the order detail page as long as they're still Pending or Processing. After that, please contact support.",
    },
    {
        "question": "What payment methods do you accept?",
        "answer": "We accept all major credit/debit cards, PayPal, and cash on delivery in select regions.",
    },
    {
        "question": "Is my payment information secure?",
        "answer": "Yes. We never store raw card details on our servers, and all traffic is encrypted in transit.",
    },
]


def faq(request):
    return render(request, "pages/faq.html", {"faq_items": FAQ_ITEMS})
