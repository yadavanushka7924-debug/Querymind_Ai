"""Seed script to populate e-commerce database with realistic Indian sample data.

Populates:
- 8 Categories
- 60 Products
- 200 Customers (Indian names & cities)
- 3000 Orders (spread across 2025 and 2026)
- ~6000-8000 Order Items matching order totals
"""
import random
from datetime import date, timedelta
from sqlalchemy.orm import Session
from database import engine, SessionLocal, Base
from models import Category, Product, Customer, Order, OrderItem


CATEGORIES = [
    "Electronics",
    "Fashion & Apparel",
    "Home & Kitchen",
    "Books & Stationery",
    "Beauty & Personal Care",
    "Sports & Fitness",
    "Groceries & Gourmet",
    "Toys & Baby Care",
]

PRODUCTS_DATA = [
    # Electronics (category 0)
    ("boAt Rockerz 450 Bluetooth Headphones", 0, 1499.0, 120),
    ("Noise ColorFit Pulse Smartwatch", 0, 1999.0, 95),
    ("OnePlus Nord CE 3 Lite 5G", 0, 19999.0, 45),
    ("Realme Buds Air 5 Pro", 0, 4499.0, 80),
    ("Samsung Galaxy Tab A9", 0, 12999.0, 35),
    ("Mi Power Bank 20000mAh", 0, 2199.0, 150),
    ("Portronics Wireless Mouse", 0, 499.0, 210),
    ("Zebronics Mechanical Gaming Keyboard", 0, 2499.0, 60),

    # Fashion & Apparel (category 1)
    ("FabIndia Men Pure Cotton Kurta", 1, 1890.0, 85),
    ("Biba Women Anarkali Suit Set", 1, 3499.0, 50),
    ("Levi's Men Slim Fit Jeans", 1, 2799.0, 90),
    ("Allen Solly Formal Slim Shirt", 1, 1699.0, 110),
    ("Manyavar Silk Blend Sherwani", 1, 8999.0, 25),
    ("W for Woman Printed Straight Kurta", 1, 1299.0, 75),
    ("Puma Unisex Smashic Sneakers", 1, 2999.0, 65),
    ("Wildcraft 35L Casual Backpack", 1, 1599.0, 130),

    # Home & Kitchen (category 2)
    ("Prestige Deluxe Alpha Pressure Cooker 3L", 2, 2150.0, 70),
    ("Milton Thermosteel Hot & Cold Flask 1L", 2, 940.0, 180),
    ("Bajaj Rex 500W Mixer Grinder", 2, 2399.0, 55),
    ("Hawkins Futura Hard Anodised Kadai", 2, 1750.0, 60),
    ("Philips HD6975 25L Oven Toaster Grill", 2, 6499.0, 30),
    ("Solimo Microfibre Bedding Comforter", 2, 1299.0, 80),
    ("Cello Opalware Dinner Set 18 Pcs", 2, 1899.0, 45),
    ("Kent Grand RO Water Purifier", 2, 14500.0, 20),

    # Books & Stationery (category 3)
    ("The Psychology of Money - Morgan Housel", 3, 320.0, 250),
    ("Atomic Habits - James Clear", 3, 450.0, 230),
    ("Wings of Fire - A.P.J. Abdul Kalam", 3, 299.0, 180),
    ("The Immortals of Meluha - Amish", 3, 350.0, 140),
    ("Classmate Spiral Notebook 6-Pack", 3, 420.0, 300),
    ("Parker Vector Standard Fountain Pen", 3, 380.0, 120),
    ("Camlin Artist Water Color 24 Shades", 3, 260.0, 95),
    ("Casio FX-991CW Scientific Calculator", 3, 1495.0, 85),

    # Beauty & Personal Care (category 4)
    ("Mamaearth Onion Hair Oil 250ml", 4, 499.0, 160),
    ("The Derma Co 1% Hyaluronic Sunscreen", 4, 449.0, 190),
    ("Biotique Morning Nectar Moisturizer", 4, 280.0, 140),
    ("Forest Essentials Ayurvedic Facial Cleanser", 4, 1375.0, 40),
    ("mCaffeine Naked & Raw Coffee Face Scrub", 4, 349.0, 125),
    ("Khadi Natural Neem Face Wash", 4, 199.0, 200),
    ("Plum Green Tea Renewed Clarity Night Gel", 4, 520.0, 80),
    ("Minimalist 10% Niacinamide Serum", 4, 599.0, 110),

    # Sports & Fitness (category 5)
    ("Boldfit NBR Yoga Mat with Strap", 5, 799.0, 140),
    ("Cosco Light Tennis Cricket Ball (Pack of 6)", 5, 360.0, 220),
    ("Kore Rubber Dumbbells Set 10kg", 5, 1249.0, 70),
    ("Yonex Nanoray 7000 Badminton Racquet", 5, 1890.0, 65),
    ("Strauss Skipping Rope with Counter", 5, 299.0, 190),
    ("Nivia Storm Football Size 5", 5, 749.0, 85),
    ("Optimum Nutrition Gold Standard Whey 1kg", 5, 3299.0, 50),
    ("Decathlon Quechua Hiking Flask 0.8L", 5, 599.0, 115),

    # Groceries & Gourmet (category 6)
    ("Tata Tea Gold Premium Black Tea 1kg", 6, 520.0, 240),
    ("India Gate Basmati Rice Classic 5kg", 6, 850.0, 150),
    ("Fortune Sunlite Refined Sunflower Oil 5L", 6, 780.0, 130),
    ("Aashirvaad Superior MP Sharbati Atta 10kg", 6, 490.0, 160),
    ("Dabur 100% Pure Honey 500g", 6, 230.0, 210),
    ("Nutraj California Almonds 500g", 6, 475.0, 180),
    ("Tata Sampann Unpolished Toor Dal 1kg", 6, 175.0, 260),
    ("Epigamia Greek Yogurt Natural 400g", 6, 150.0, 90),

    # Toys & Baby Care (category 7)
    ("Lego Classic Creative Bricks Box", 7, 1499.0, 55),
    ("Pampers All Round Protection Baby Pants M", 7, 999.0, 170),
    ("Himalaya Baby Lotion 400ml", 7, 265.0, 190),
    ("Funskool Giggles Stacking Barrels", 7, 349.0, 110),
    ("Hot Wheels 5-Car Gift Pack", 7, 749.0, 85),
    ("Barbie Fashionistas Doll", 7, 899.0, 60),
    ("Shumee Wooden Activity Walker", 7, 2499.0, 30),
    ("Chicco Baby Moments Gentle Body Wash", 7, 450.0, 120),
]

INDIAN_FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Aayush",
    "Krishna", "Ishan", "Shaurya", "Atharva", "Advik", "Pranav", "Dhruv", "Kabir",
    "Ritvik", "Ananya", "Diya", "Aadhya", "Saanvi", "Pari", "Kiara", "Myra",
    "Riya", "Anvi", "Sneha", "Ishita", "Tanvi", "Pooja", "Meera", "Priya",
    "Kavya", "Aditi", "Ritu", "Neha", "Swati", "Shreya", "Divya", "Anjali",
    "Rohit", "Rahul", "Amit", "Vikas", "Suresh", "Ramesh", "Manish", "Deepak",
    "Alok", "Nikhil", "Abhishek", "Arpita", "Anushka", "Anmol", "Gaurav", "Varun",
    "Kunal", "Sachin", "Rajesh", "Sunita", "Harsh", "Mayank", "Chetan", "Tanya",
]

INDIAN_LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Mehta", "Gupta", "Kumar", "Singh", "Iyer",
    "Rao", "Nair", "Das", "Chatterjee", "Banerjee", "Mukherjee", "Joshi",
    "Kulkarni", "Deshmukh", "Reddy", "Choudhury", "Bhatt", "Mishra", "Pandey",
    "Yadav", "Thakur", "Jain", "Agarwal", "Saxena", "Tiwari", "Chauhan", "Bhatia",
]

INDIAN_CITIES_STATES = [
    ("Mumbai", "Maharashtra"),
    ("Pune", "Maharashtra"),
    ("Nagpur", "Maharashtra"),
    ("Bengaluru", "Karnataka"),
    ("Mysuru", "Karnataka"),
    ("Delhi", "Delhi"),
    ("Hyderabad", "Telangana"),
    ("Chennai", "Tamil Nadu"),
    ("Coimbatore", "Tamil Nadu"),
    ("Kolkata", "West Bengal"),
    ("Ahmedabad", "Gujarat"),
    ("Surat", "Gujarat"),
    ("Jaipur", "Rajasthan"),
    ("Lucknow", "Uttar Pradesh"),
    ("Kanpur", "Uttar Pradesh"),
    ("Kochi", "Kerala"),
    ("Thiruvananthapuram", "Kerala"),
    ("Chandigarh", "Punjab"),
    ("Indore", "Madhya Pradesh"),
    ("Bhopal", "Madhya Pradesh"),
    ("Patna", "Bihar"),
    ("Bhubaneswar", "Odisha"),
]

ORDER_STATUSES = ["Delivered", "Cancelled", "Pending", "Returned"]
STATUS_WEIGHTS = [0.65, 0.15, 0.10, 0.10]

PAYMENT_METHODS = ["UPI", "Card", "COD", "NetBanking"]
PAYMENT_WEIGHTS = [0.50, 0.25, 0.15, 0.10]


def seed_database(force: bool = False):
    """Seed the database with sample categories, products, customers, orders, and items."""
    # Ensure all tables exist
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        existing_categories = db.query(Category).count()
        if existing_categories > 0 and not force:
            print("Database already populated with seed data. Skipping seed.")
            return

        if force:
            print("Force re-seeding database: clearing existing business tables...")
            db.query(OrderItem).delete()
            db.query(Order).delete()
            db.query(Product).delete()
            db.query(Customer).delete()
            db.query(Category).delete()
            db.commit()

        print("Seeding categories...")
        cat_objs = []
        for name in CATEGORIES:
            cat = Category(name=name)
            db.add(cat)
            cat_objs.append(cat)
        db.flush()

        print("Seeding 60 products...")
        prod_objs = []
        for name, cat_idx, price, stock in PRODUCTS_DATA:
            prod = Product(
                name=name,
                category_id=cat_objs[cat_idx].id,
                price=price,
                stock=stock,
            )
            db.add(prod)
            prod_objs.append(prod)
        db.flush()

        print("Seeding 200 customers with Indian names and cities...")
        random.seed(42)  # Deterministic realistic data
        cust_objs = []
        used_emails = set()
        for i in range(200):
            fn = random.choice(INDIAN_FIRST_NAMES)
            ln = random.choice(INDIAN_LAST_NAMES)
            full_name = f"{fn} {ln}"
            city, state = random.choice(INDIAN_CITIES_STATES)
            base_email = f"{fn.lower()}.{ln.lower()}{i+1}@example.com"
            while base_email in used_emails:
                base_email = f"{fn.lower()}.{ln.lower()}{random.randint(100, 9999)}@example.com"
            used_emails.add(base_email)

            # Signup date between 2023-01-01 and 2024-12-31
            days_offset = random.randint(0, 720)
            signup_d = date(2023, 1, 1) + timedelta(days=days_offset)

            cust = Customer(
                name=full_name,
                email=base_email,
                city=city,
                state=state,
                signup_date=signup_d,
            )
            db.add(cust)
            cust_objs.append(cust)
        db.flush()

        print("Seeding 3000 orders spread across every month of 2025 and 2026...")
        total_orders = 3000
        # 24 months across 2025 and 2026
        # Distribute ~125 orders per month
        orders_per_month = total_orders // 24  # 125
        order_count = 0

        for year in [2025, 2026]:
            for month in range(1, 13):
                # Determine days in month
                if month in (1, 3, 5, 7, 8, 10, 12):
                    max_day = 31
                elif month in (4, 6, 9, 11):
                    max_day = 30
                else:
                    max_day = 29 if year == 2024 else 28  # 2025 and 2026 are not leap years

                # Month target
                target = orders_per_month
                if year == 2026 and month == 12:
                    target = total_orders - order_count  # cover remainder

                for _ in range(target):
                    day = random.randint(1, max_day)
                    order_d = date(year, month, day)
                    cust = random.choice(cust_objs)
                    status = random.choices(ORDER_STATUSES, weights=STATUS_WEIGHTS)[0]
                    payment = random.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS)[0]

                    # 1 to 4 items
                    num_items = random.randint(1, 4)
                    selected_prods = random.sample(prod_objs, num_items)

                    # Create order first with temporary total_amount
                    order = Order(
                        customer_id=cust.id,
                        order_date=order_d,
                        status=status,
                        payment_method=payment,
                        total_amount=0.0,
                    )
                    db.add(order)
                    db.flush()

                    order_total = 0.0
                    for prod in selected_prods:
                        qty = random.randint(1, 3)
                        unit_p = prod.price
                        item_total = qty * unit_p
                        order_total += item_total

                        item = OrderItem(
                            order_id=order.id,
                            product_id=prod.id,
                            quantity=qty,
                            unit_price=unit_p,
                        )
                        db.add(item)

                    order.total_amount = round(order_total, 2)
                    order_count += 1

        db.commit()
        print(f"Successfully seeded database: 8 categories, 60 products, 200 customers, {order_count} orders.")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database(force=True)
