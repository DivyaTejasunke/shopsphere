"""
Management command: python manage.py seed_data

Creates a realistic demo dataset:
  - 1 superuser admin
  - 5 test customer accounts
  - 6 product categories
  - 10 brands
  - ~40 products with prices, stock levels, and some on sale
  - Sample reviews on several products

Safe to re-run: uses get_or_create to avoid duplicates.
"""
import random
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from accounts.models import Profile
from products.models import Brand, Category, Product, Review


CATEGORIES = [
    {"name": "Electronics", "description": "Laptops, phones, accessories, and more tech essentials."},
    {"name": "Clothing", "description": "Everyday wear, activewear, and seasonal fashion."},
    {"name": "Home & Kitchen", "description": "Everything to make your living space a little better."},
    {"name": "Books", "description": "Fiction, non-fiction, technical, and everything in between."},
    {"name": "Sports & Outdoors", "description": "Gear for every sport and adventure."},
    {"name": "Beauty & Health", "description": "Skincare, haircare, supplements, and wellness products."},
]

BRANDS = [
    "TechFlow", "Luminary", "Crestwood", "Pinnacle", "Nordhaus",
    "Solace", "Zenith", "ArcLight", "Verdant", "Kinetic",
]

PRODUCTS = [
    # Electronics
    {"name": "TechFlow UltraSlim Laptop 14\"", "category": "Electronics", "brand": "TechFlow",
     "price": "899.99", "discount_price": "749.99", "stock": 15, "featured": True,
     "description": "A sleek 14-inch laptop with a 12th-gen Intel Core i5, 16 GB RAM, 512 GB NVMe SSD. All-day battery life (up to 14 hours), backlit keyboard, and a stunning 2K IPS display.",
     "short": "Slim, fast, all-day battery. The everyday laptop done right."},
    {"name": "ArcLight Wireless Earbuds Pro", "category": "Electronics", "brand": "ArcLight",
     "price": "129.99", "discount_price": "89.99", "stock": 42, "featured": True,
     "description": "Active noise-cancellation, 32-hour total battery, IPX5 water resistance, and a custom EQ app. Crystal-clear calls and rich sound, whether you're commuting or at your desk.",
     "short": "32-hour battery, ANC, IPX5. Earbuds that keep up with your day."},
    {"name": "Zenith 4K Monitor 27\"", "category": "Electronics", "brand": "Zenith",
     "price": "549.00", "stock": 8, "featured": False,
     "description": "27-inch IPS panel, 4K UHD resolution, 144 Hz refresh rate, DisplayPort + HDMI, USB-C power delivery 65W. Ideal for creative professionals and gamers alike.",
     "short": "4K, 144 Hz, USB-C power — a monitor that does it all."},
    {"name": "Pinnacle Mechanical Keyboard", "category": "Electronics", "brand": "Pinnacle",
     "price": "149.99", "stock": 23,
     "description": "Full-size mechanical keyboard with tactile brown switches, RGB backlighting (per-key), USB-C detachable cable, and aluminum top plate. Compatible with Windows and macOS.",
     "short": "Tactile brown switches, RGB, USB-C. Typing redefined."},
    {"name": "TechFlow Portable Charger 20000mAh", "category": "Electronics", "brand": "TechFlow",
     "price": "49.99", "discount_price": "34.99", "stock": 60,
     "description": "20,000 mAh capacity with 65W USB-C Power Delivery output. Charges laptops, phones, tablets. Compact enough for a day bag. LED fuel gauge.",
     "short": "65W PD, 20000mAh. Powers your whole arsenal."},
    {"name": "Kinetic Smart Home Hub", "category": "Electronics", "brand": "Kinetic",
     "price": "79.99", "stock": 19, "featured": True,
     "description": "Central hub for all your smart home devices. Compatible with Zigbee, Z-Wave, Wi-Fi, and Thread. Local processing — your data stays home. Voice-control ready.",
     "short": "One hub to rule all your smart home devices, with no cloud dependency."},

    # Clothing
    {"name": "Crestwood Merino Crew Neck", "category": "Clothing", "brand": "Crestwood",
     "price": "89.00", "discount_price": "59.00", "stock": 35, "featured": True,
     "description": "100% Merino wool crew-neck sweater. Temperature-regulating, odour-resistant, machine washable on gentle cycle. Available in charcoal, navy, and oat.",
     "short": "Merino wool that wears well everywhere, washable, and long-lasting."},
    {"name": "Nordhaus Trail Running Shorts", "category": "Clothing", "brand": "Nordhaus",
     "price": "55.00", "stock": 48,
     "description": "Lightweight 4-inch running shorts with built-in liner, zippered back pocket, and reflective details. Quick-dry fabric keeps you cool on long runs.",
     "short": "Lightweight, quick-dry running shorts with built-in liner."},
    {"name": "Solace French Terry Hoodie", "category": "Clothing", "brand": "Solace",
     "price": "75.00", "discount_price": "55.00", "stock": 29,
     "description": "French terry cotton hoodie with kangaroo pocket, ribbed cuffs, and a relaxed fit. Pre-washed for instant softness. Available in 6 colours.",
     "short": "A relaxed, pre-washed hoodie that's instantly soft out of the box."},
    {"name": "Verdant Linen Shirt", "category": "Clothing", "brand": "Verdant",
     "price": "65.00", "stock": 0,
     "description": "Relaxed-fit linen shirt with button-down collar, chest pocket, and roll-tab sleeves. Perfect for warm weather. 100% European linen.",
     "short": "Relaxed linen shirt for warm-weather days."},
    {"name": "Pinnacle Performance Tee", "category": "Clothing", "brand": "Pinnacle",
     "price": "35.00", "stock": 80,
     "description": "Moisture-wicking performance t-shirt with flatlock seams to prevent chafing. UPF 30+ sun protection. Great for gym, hiking, or just a hot day.",
     "short": "Moisture-wicking, UPF 30+. The workhorse t-shirt of your wardrobe."},

    # Home & Kitchen
    {"name": "Luminary Pour-Over Coffee Set", "category": "Home & Kitchen", "brand": "Luminary",
     "price": "59.99", "discount_price": "44.99", "stock": 22, "featured": True,
     "description": "Borosilicate glass pour-over dripper with gooseneck kettle (600ml), stainless steel filter, and three paper filter starter packs. Craft café-quality coffee at home.",
     "short": "Everything you need to brew exceptional pour-over coffee at home."},
    {"name": "Crestwood Chef's Knife 8\"", "category": "Home & Kitchen", "brand": "Crestwood",
     "price": "89.00", "stock": 14,
     "description": "High-carbon German steel blade with full tang construction, triple-riveted ergonomic handle. Razor sharp out of the box. Lifetime warranty against manufacturing defects.",
     "short": "High-carbon German steel, full tang, lifetime warranty. The last chef's knife you'll buy."},
    {"name": "Solace Scented Soy Candle Set", "category": "Home & Kitchen", "brand": "Solace",
     "price": "34.99", "stock": 55,
     "description": "Set of 3 hand-poured soy wax candles in glass jars: Cedarwood & Amber, Coastal Breeze, and Lemon Verbena. 40-hour burn time each. Phthalate-free fragrance.",
     "short": "Three hand-poured soy candles, 40-hour burn time each. Your space, elevated."},
    {"name": "Verdant Cast Iron Skillet 10\"", "category": "Home & Kitchen", "brand": "Verdant",
     "price": "44.99", "stock": 31,
     "description": "Pre-seasoned 10-inch cast iron skillet compatible with all cooktops including induction. Virtually non-stick from day one, and only gets better with use.",
     "short": "Pre-seasoned cast iron that improves with every cook."},
    {"name": "ArcLight LED Desk Lamp", "category": "Home & Kitchen", "brand": "ArcLight",
     "price": "39.99", "discount_price": "29.99", "stock": 27,
     "description": "5-level dimming, 3 colour temperatures (warm/natural/cool), USB-A charging port, memory function, and a 360° adjustable arm. CRI >90 for accurate colour rendition.",
     "short": "5-step dimming, USB charging, 360° adjustable. Light done thoughtfully."},
    {"name": "Kinetic Air Purifier Pro", "category": "Home & Kitchen", "brand": "Kinetic",
     "price": "199.00", "discount_price": "159.00", "stock": 9, "featured": True,
     "description": "True HEPA H13 filter captures 99.97% of particles ≥0.3μm. Coverage up to 500 sq ft. Whisper-quiet night mode (22dB). Real-time AQI display and app control.",
     "short": "HEPA H13, 500 sq ft coverage, whisper quiet. Breathe better air."},

    # Books
    {"name": "The Pragmatic Programmer, 20th Ed.", "category": "Books", "brand": "Luminary",
     "price": "49.99", "stock": 33,
     "description": "The seminal software development book, fully updated for the modern era. Covers career advice, coding best practices, tooling, and the philosophy of pragmatic software craftsmanship.",
     "short": "The essential guide to thoughtful software craftsmanship — now fully updated."},
    {"name": "Designing Data-Intensive Applications", "category": "Books", "brand": "Luminary",
     "price": "59.99", "stock": 18, "featured": True,
     "description": "Martin Kleppmann's comprehensive guide to the principles behind databases, distributed systems, and data pipelines. Invaluable for backend and data engineers.",
     "short": "The definitive guide to databases, distributed systems, and data architecture."},
    {"name": "Atomic Habits", "category": "Books", "brand": "Luminary",
     "price": "27.99", "discount_price": "19.99", "stock": 75,
     "description": "James Clear's bestselling framework for building good habits and breaking bad ones. Simple, science-backed, and immediately actionable. Over 10 million copies sold.",
     "short": "A practical, science-backed framework for building habits that stick."},
    {"name": "The Creative Act", "category": "Books", "brand": "Luminary",
     "price": "32.00", "stock": 25,
     "description": "Rick Rubin's meditation on the creative process — not just for artists, but for anyone seeking to bring something new into the world. A book to return to again and again.",
     "short": "Rick Rubin on creativity, attention, and the practice of making things."},

    # Sports & Outdoors
    {"name": "Nordhaus 35L Trail Pack", "category": "Sports & Outdoors", "brand": "Nordhaus",
     "price": "169.00", "discount_price": "129.00", "stock": 12, "featured": True,
     "description": "35L ventilated backpack with adjustable torso fit, hydration sleeve, rain cover, and hipbelt pockets. Designed for day hikes and overnight trips. 1.3 kg.",
     "short": "35L ventilated trail pack with rain cover. Built for wherever the trail goes."},
    {"name": "Kinetic Jump Rope Pro", "category": "Sports & Outdoors", "brand": "Kinetic",
     "price": "24.99", "stock": 90,
     "description": "Ball-bearing speed rope with adjustable aircraft-grade cable, ergonomic foam handles, and a carry bag. Suitable for beginners to competitive athletes.",
     "short": "Speed rope with ball bearings and ergonomic handles. Train anywhere."},
    {"name": "Pinnacle Yoga Mat 6mm", "category": "Sports & Outdoors", "brand": "Pinnacle",
     "price": "49.99", "discount_price": "39.99", "stock": 44,
     "description": "6mm thick non-slip yoga mat in sustainable TPE material. Alignment lines, carrying strap, and moisture-wicking top surface. 183 x 61 cm.",
     "short": "Sustainable TPE, 6mm cushion, alignment lines. Your most-used workout accessory."},
    {"name": "ArcLight Headlamp 600 Lumen", "category": "Sports & Outdoors", "brand": "ArcLight",
     "price": "44.99", "stock": 6,
     "description": "600-lumen rechargeable headlamp (USB-C) with three modes (high/low/red), 90° tilt, IPX6 waterproof, and 100-hour runtime on low. Weighs just 85g.",
     "short": "600 lumens, USB-C rechargeable, IPX6. Light for any adventure."},
    {"name": "Verdant Bamboo Water Bottle 750ml", "category": "Sports & Outdoors", "brand": "Verdant",
     "price": "32.00", "stock": 65,
     "description": "Double-wall insulated stainless steel bottle with a bamboo lid and loop handle. Keeps drinks cold 24 hours, hot 12 hours. 750ml. BPA-free.",
     "short": "Stainless steel, bamboo lid, 24h cold, 12h hot. Sustainable sipping."},

    # Beauty & Health
    {"name": "Luminary Vitamin C Serum 30ml", "category": "Beauty & Health", "brand": "Luminary",
     "price": "38.00", "discount_price": "28.00", "stock": 51, "featured": True,
     "description": "20% L-ascorbic acid serum stabilized with ferulic acid and vitamin E. Brightens, firms, and protects against free-radical damage. Fragrance-free, dermatologist tested.",
     "short": "20% Vitamin C, ferulic acid, fragrance-free. Dermatologist-tested brightening serum."},
    {"name": "Solace Magnesium Sleep Complex", "category": "Beauty & Health", "brand": "Solace",
     "price": "29.99", "discount_price": "22.99", "stock": 68,
     "description": "Magnesium glycinate + L-theanine supplement in capsule form. Supports relaxation, deeper sleep, and muscle recovery. 60 capsules, 30-day supply. Vegan, non-GMO.",
     "short": "Magnesium glycinate + L-theanine. Better sleep, naturally."},
    {"name": "Zenith Face SPF 50+ PA++++", "category": "Beauty & Health", "brand": "Zenith",
     "price": "22.00", "stock": 43,
     "description": "Lightweight, non-greasy SPF 50+ broad-spectrum sunscreen suitable for all skin types. No white cast, water-resistant for 80 minutes. Reef-safe formula.",
     "short": "SPF 50+, no white cast, reef-safe. Sunscreen you'll actually wear."},
    {"name": "Crestwood Natural Deodorant Balm", "category": "Beauty & Health", "brand": "Crestwood",
     "price": "16.00", "stock": 82,
     "description": "Baking soda-free natural deodorant in solid balm form. Scented with cedarwood and sage. Works for up to 24 hours without aluminum or synthetic fragrance.",
     "short": "Aluminum-free, baking soda-free, all-day protection."},
    {"name": "Nordhaus Foam Roller Set", "category": "Beauty & Health", "brand": "Nordhaus",
     "price": "39.99", "stock": 37,
     "description": "Set of 3 foam rollers (high-density 90cm, trigger-point 45cm, and mini-roller 15cm) for myofascial release, post-workout recovery, and mobility work.",
     "short": "Three rollers for every muscle group. Recover smarter, not harder."},
]

REVIEW_TEXTS = [
    ("Really impressed", "Exceeded my expectations — quality is top-notch and shipping was quick.", 5),
    ("Solid product", "Does exactly what it says on the tin. Would definitely recommend.", 4),
    ("Great value", "For the price, you can't ask for much more. Very happy with this purchase.", 5),
    ("Good but not perfect", "Works well overall but the packaging could be better. Product itself is great.", 4),
    ("Highly recommend", "I've bought from ShopSphere before and they never disappoint.", 5),
    ("Decent quality", "Happy with the quality for this price range. Will order again.", 4),
    ("Exactly as described", "No surprises — product matches the description perfectly.", 5),
    ("Good purchase", "Arrived quickly, well packaged, and does the job.", 4),
    ("Worth every penny", "A bit of a splurge but genuinely worth it. Uses it every day.", 5),
    ("Satisfied customer", "Fourth time ordering this. Never been let down.", 5),
]


class Command(BaseCommand):
    help = "Seeds the database with realistic demo data for ShopSphere."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Clear existing products, brands, and categories before seeding.")

    def handle(self, *args, **options):
        if options["clear"]:
            self.stdout.write("Clearing existing catalog data...")
            Product.objects.all().delete()
            Brand.objects.all().delete()
            Category.objects.all().delete()

        self.stdout.write("Creating admin user...")
        admin, created = User.objects.get_or_create(username="admin")
        if created:
            admin.set_password("admin123")
            admin.is_staff = True
            admin.is_superuser = True
            admin.first_name = "Shop"
            admin.last_name = "Admin"
            admin.email = "admin@shopsphere.example"
            admin.save()
            self.stdout.write(self.style.SUCCESS("  Created superuser: admin / admin123"))
        else:
            self.stdout.write("  Admin user already exists, skipping.")

        self.stdout.write("Creating customer accounts...")
        customers = []
        for i, (first, last, username) in enumerate([
            ("Alex", "Kim", "alexkim"),
            ("Sam", "Patel", "sampatel"),
            ("Jordan", "Rivera", "jrivera"),
            ("Casey", "Nguyen", "caseyng"),
            ("Morgan", "Lee", "morganlee"),
        ]):
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password("customer123")
                user.first_name = first
                user.last_name = last
                user.email = f"{username}@example.com"
                user.save()
            customers.append(user)
        self.stdout.write(f"  {len(customers)} customer accounts ready (password: customer123)")

        self.stdout.write("Creating brands...")
        brand_map = {}
        for name in BRANDS:
            brand, _ = Brand.objects.get_or_create(name=name)
            brand_map[name] = brand
        self.stdout.write(f"  {len(brand_map)} brands ready.")

        self.stdout.write("Creating categories...")
        category_map = {}
        for cat_data in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=cat_data["name"],
                defaults={"description": cat_data["description"], "is_active": True},
            )
            category_map[cat_data["name"]] = cat
        self.stdout.write(f"  {len(category_map)} categories ready.")

        self.stdout.write("Creating products...")
        products_created = 0
        for p_data in PRODUCTS:
            category = category_map[p_data["category"]]
            brand = brand_map.get(p_data["brand"])
            product, created = Product.objects.get_or_create(
                name=p_data["name"],
                defaults={
                    "category": category,
                    "brand": brand,
                    "description": p_data["description"],
                    "short_description": p_data.get("short", ""),
                    "price": Decimal(p_data["price"]),
                    "discount_price": Decimal(p_data["discount_price"]) if p_data.get("discount_price") else None,
                    "stock_quantity": p_data["stock"],
                    "is_active": True,
                    "is_featured": p_data.get("featured", False),
                },
            )
            if created:
                products_created += 1
        self.stdout.write(f"  {products_created} new products created ({len(PRODUCTS)} total in script).")

        self.stdout.write("Creating reviews...")
        reviews_created = 0
        all_products = list(Product.objects.all())
        random.seed(42)
        for product in random.sample(all_products, min(20, len(all_products))):
            reviewers = random.sample(customers, random.randint(1, min(3, len(customers))))
            for user in reviewers:
                if Review.objects.filter(product=product, user=user).exists():
                    continue
                title, comment, rating = random.choice(REVIEW_TEXTS)
                Review.objects.create(
                    product=product,
                    user=user,
                    rating=rating,
                    title=title,
                    comment=comment,
                    is_verified_purchase=True,
                )
                reviews_created += 1
        self.stdout.write(f"  {reviews_created} reviews created.")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("✓ Seed data complete!"))
        self.stdout.write("  Admin login:    admin / admin123")
        self.stdout.write("  Customer login: alexkim / customer123  (or any seeded username)")
        self.stdout.write("  Browse store:   http://127.0.0.1:8000/")
        self.stdout.write("  Staff dashboard: http://127.0.0.1:8000/dashboard/")
        self.stdout.write("  Django admin:   http://127.0.0.1:8000/admin/")
        self.stdout.write("  API root:       http://127.0.0.1:8000/api/")
