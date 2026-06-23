# ShopSphere

A production-ready, full-featured Django e-commerce web application.

Built with Django 5.2 (LTS), Django REST Framework, Bootstrap 5, and SQLite (PostgreSQL-ready). Ships with a complete staff dashboard, REST API, order tracking, wishlist, reviews, and a custom CSS design system.

---

## Features

- **User accounts** — registration, login, profile management, password reset, avatar upload, default shipping address
- **Product catalog** — categories, brands, search, filtering (price range, brand, stock), sorting, pagination, recently viewed, related products
- **Product detail** — image gallery with thumbnail swap, star ratings, reviews tab
- **Cart** — session-based for guests, database-backed for logged-in users, automatic merge on login
- **Checkout** — shipping form pre-filled from profile, payment method selection, stock validation at order time, atomic order creation
- **Order management** — order history, detail with status tracker (Pending → Processing → Shipped → Delivered), cancel action that restocks items
- **Wishlist** — AJAX toggle with heart icon, requires login
- **Staff dashboard** — separate from Django admin: overview with KPI stats + low stock alerts, product CRUD with image management, category CRUD, order status management, customer list
- **REST API** — full DRF API at `/api/` covering products, categories, brands, reviews, cart (auth-only), orders (auth-only), user registration and profile
- **Pages** — homepage with hero + featured/new/best-seller rows, about, contact (saves to DB), FAQ with accordion
- **Security** — CSRF on all forms, login_required/staff_required guards, atomic order creation, production security headers auto-enabled when DEBUG=False
- **Tests** — 50 unit and integration tests covering models, views, cart, auth flows, and API endpoints

---

## Project structure

```
ecommerce_project/
├── manage.py
├── requirements.txt
├── .env.example            ← copy to .env for local config
├── .gitignore
├── tests.py                ← root-level test suite (50 tests)
│
├── ecommerce/              ← Django project package
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── accounts/               ← User management
│   ├── models.py           → Profile (OneToOne → User)
│   ├── views.py            → register, login, logout, profile
│   ├── forms.py            → RegisterForm, ProfileUpdateForm
│   └── signals.py          → auto-create Profile on User save
│
├── products/               ← Catalog
│   ├── models.py           → Category, Brand, Product, ProductImage, Review
│   ├── views.py            → product_list, product_detail, submit_review, ajax_search_suggestions
│   ├── context_processors.py → nav_categories (injected globally)
│   └── management/commands/seed_data.py
│
├── cart/                   ← Shopping cart
│   ├── models.py           → Cart, CartItem (DB-backed, one per user)
│   ├── cart.py             → Cart helper (unified session+DB API)
│   └── context_processors.py → site_cart, site_cart_count
│
├── orders/                 ← Order processing
│   ├── models.py           → Order, OrderItem, ShippingAddress
│   └── views.py            → checkout (atomic), confirmation, history, detail, cancel
│
├── wishlist/               ← Product wishlist
│   └── models.py           → Wishlist, WishlistItem
│
├── pages/                  ← Static-ish pages
│   ├── models.py           → ContactMessage
│   └── views.py            → home, about, contact, faq
│
├── dashboard/              ← Staff-only management UI
│   ├── decorators.py       → @staff_required
│   └── views.py            → stats home, product/category/order/customer CRUD
│
├── api/                    ← Django REST Framework API
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── permissions.py      → IsAdminOrReadOnly, IsOwnerOrReadOnly, IsOwner
│
├── templates/              ← All HTML templates
│   ├── base.html
│   ├── includes/           → navbar, footer, product_card
│   ├── products/
│   ├── cart/
│   ├── orders/
│   ├── accounts/
│   ├── wishlist/
│   ├── pages/
│   ├── dashboard/
│   ├── 404.html
│   └── 500.html
│
└── static/
    ├── css/style.css       ← Custom design system (CSS custom properties)
    └── js/main.js          ← Vanilla JS: live search, AJAX cart, quantity selectors
```

---

## Database schema (key relationships)

```
User ─────┬────── Profile (1:1)
          ├────── Cart ─────── CartItem ──── Product
          ├────── Order ───────OrderItem ─── Product (snapshot)
          │         └───────── ShippingAddress
          ├────── Wishlist ─── WishlistItem ─ Product
          └────── Review ───── Product

Product ──────── Category
         └────── Brand
         └────── ProductImage
```

**Design notes:**
- `CartItem.unit_price` stores the product's price at time of adding to cart
- `OrderItem.product_name` and `.price` are snapshot fields — the source product can be deleted without losing order history
- Guests get a session-based cart; on login, it merges into their DB-backed cart via `merge_session_cart_into_db()`

---

## Installation

### Prerequisites

- Python 3.10+ (3.12 recommended)
- pip

### Steps

```bash
# 1. Clone / unzip the project
cd ecommerce_project

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # macOS / Linux
venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (optional — defaults work out of the box)
cp .env.example .env
# Edit .env if needed

# 5. Apply database migrations
python manage.py migrate

# 6. Load sample data
python manage.py seed_data

# 7. Run the development server
python manage.py runserver
```

Browse to **http://127.0.0.1:8000/** and you're live.

### Default credentials (after seed_data)

| Role | Username | Password |
|------|----------|----------|
| Superuser / Staff | `admin` | `admin123` |
| Customer | `alexkim` | `customer123` |
| Customer | `sampatel` | `customer123` |

---

## Key URLs

| URL | Description |
|-----|-------------|
| `/` | Homepage |
| `/products/` | Product listing |
| `/products/<slug>/` | Product detail |
| `/cart/` | Shopping cart |
| `/orders/checkout/` | Checkout (login required) |
| `/orders/history/` | Order history (login required) |
| `/accounts/register/` | Registration |
| `/accounts/login/` | Login |
| `/accounts/profile/` | Profile (login required) |
| `/dashboard/` | Staff dashboard (staff only) |
| `/admin/` | Django admin |
| `/api/` | REST API root (browsable) |

---

## REST API

Base URL: `/api/`  
Authentication: Session (browsable API login at `/api/auth/login/`) or HTTP Basic

### Endpoints

| Method | URL | Auth | Description |
|--------|-----|------|-------------|
| GET | `/api/products/` | Public | List products (supports `?search=`, `?ordering=`, `?category=`, `?brand=`) |
| GET | `/api/products/<slug>/` | Public | Product detail with nested images, reviews |
| POST | `/api/products/` | Staff | Create product |
| PUT/PATCH | `/api/products/<slug>/` | Staff | Update product |
| GET | `/api/categories/` | Public | List categories |
| GET | `/api/brands/` | Public | List brands |
| GET | `/api/reviews/` | Public | List reviews (`?product=<slug>`) |
| POST | `/api/reviews/` | Auth | Submit review |
| POST | `/api/users/register/` | Public | Register new user |
| GET/PATCH | `/api/users/me/` | Auth | Current user profile |
| GET | `/api/cart/` | Auth | View cart |
| POST | `/api/cart/add/` | Auth | Add item (`{"product_id": N, "quantity": N}`) |
| POST | `/api/cart/update/` | Auth | Update quantity |
| POST | `/api/cart/remove/` | Auth | Remove item |
| POST | `/api/cart/clear/` | Auth | Empty cart |
| GET | `/api/orders/` | Auth | List orders |
| GET | `/api/orders/<order_number>/` | Auth | Order detail |
| POST | `/api/orders/place/` | Auth | Place order from current cart |

---

## Configuration

All settings are controlled via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | Insecure default | **Change this in production** |
| `DJANGO_DEBUG` | `True` | Set `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `*` | Set to your domain in production |
| `DATABASE_URL` | SQLite | Set to `postgres://...` for PostgreSQL |
| `TAX_RATE` | `0.08` | Sales tax rate (8%) |
| `SHIPPING_FLAT_RATE` | `5.99` | Flat shipping fee |
| `FREE_SHIPPING_THRESHOLD` | `75.00` | Orders over this ship free |

---

## Running tests

```bash
python manage.py test tests            # Run all 50 tests
python manage.py test tests --keepdb   # Skip DB teardown/recreate for speed
python manage.py test tests -v 2       # Verbose output
```

Test coverage spans:
- Model logic (slugs, pricing, stock, order numbers, ratings)
- View responses and redirects
- Auth guards (login_required, staff_required)
- Cart total calculations
- API endpoints (public and auth-protected)

---

## Switching to PostgreSQL

```bash
pip install psycopg2-binary  # already in requirements.txt

# In .env:
DATABASE_URL=postgres://myuser:mypassword@localhost:5432/shopsphere

python manage.py migrate
python manage.py seed_data
```

---

## Production checklist

- [ ] Change `DJANGO_SECRET_KEY` to a random 50+ character string
- [ ] Set `DJANGO_DEBUG=False`
- [ ] Set `DJANGO_ALLOWED_HOSTS` to your domain(s)
- [ ] Set `DATABASE_URL` to a production PostgreSQL URL
- [ ] Run `python manage.py collectstatic`
- [ ] Set up a reverse proxy (nginx) to serve `staticfiles/` and `media/`
- [ ] Configure an SMTP email backend for password reset emails
- [ ] Set `DJANGO_SECURE_SSL_REDIRECT=True` (auto-enabled when DEBUG=False)

---

## Possible future enhancements

- Email order confirmations (SMTP config is ready in settings)
- Coupon / discount code system
- Stripe or PayPal payment integration
- Product variants (size, colour) via a Variant model
- Stock reservation during checkout to prevent overselling
- Social auth (Google, GitHub) via `django-allauth`
- Elasticsearch or Typesense for full-text search at scale
- Celery + Redis for background task (email queue, stock alerts)
- Image optimization pipeline (WebP conversion, thumbnails via Pillow)
- Multi-currency support
- Product import/export via CSV from the dashboard
