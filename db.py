"""Database schema and seed data for Arbuz IS (one shared SQLite database)."""
import os
import random
import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "arbuz.db"))

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, email TEXT UNIQUE,
    district TEXT, created_at TEXT NOT NULL
);
CREATE TABLE users (
    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('customer','staff','manager')),
    name TEXT NOT NULL, customer_id INTEGER REFERENCES customers(id)
);
CREATE TABLE suppliers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT, city TEXT,
    lead_days INTEGER NOT NULL, phone TEXT, rating REAL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, unit TEXT,
    price INTEGER NOT NULL, cost INTEGER NOT NULL, stock INTEGER NOT NULL,
    min_stock INTEGER NOT NULL, supplier_id INTEGER REFERENCES suppliers(id), emoji TEXT
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    created_at TEXT NOT NULL, status TEXT NOT NULL, subtotal INTEGER NOT NULL,
    discount INTEGER NOT NULL DEFAULT 0, delivery_fee INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL, payment_status TEXT NOT NULL, address TEXT, promo TEXT
);
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id), qty INTEGER NOT NULL, price INTEGER NOT NULL
);
CREATE TABLE order_events (
    id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    status TEXT NOT NULL, at TEXT NOT NULL, by_user TEXT
);
CREATE TABLE purchase_orders (
    id INTEGER PRIMARY KEY, supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
    product_id INTEGER NOT NULL REFERENCES products(id), qty INTEGER NOT NULL,
    status TEXT NOT NULL, created_at TEXT NOT NULL, expected_at TEXT NOT NULL
);
CREATE TABLE promotions (
    id INTEGER PRIMARY KEY, segment TEXT NOT NULL, code TEXT NOT NULL, percent INTEGER NOT NULL,
    title TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
);
"""

STATUSES = ["New", "Paid", "Packing", "On the way", "Delivered"]

SUPPLIERS = [
    ("Turkestan Melons", "Fruits", "Shymkent", 3), ("Almaty Agro Fresh", "Vegetables", "Almaty", 1),
    ("Zhetysu Orchards", "Fruits", "Taldykorgan", 2), ("Food Master", "Dairy", "Almaty", 1),
    ("Adal Milk", "Dairy", "Almaty region", 2), ("Bereke Bakery", "Bakery", "Almaty", 1),
    ("Altyn Dan", "Grocery", "Kostanay", 5), ("Steppe Meat Co", "Meat", "Almaty region", 2),
    ("Caspian Fish", "Meat", "Atyrau", 4), ("Asel Drinks", "Drinks", "Almaty", 2),
    ("Rakhat Distribution", "Grocery", "Almaty", 2), ("Greenhouse Kaskelen", "Vegetables", "Kaskelen", 1),
    ("Issyk Honey Farm", "Grocery", "Esik", 3), ("Tau Water", "Drinks", "Almaty", 1),
    ("Eco Eggs KZ", "Dairy", "Talgar", 1), ("Sarybulak Farm", "Meat", "Almaty region", 2),
    ("Kazakh Tea House", "Drinks", "Almaty", 3), ("Import Fruit Hub", "Fruits", "Almaty", 4),
    ("Organic Valley", "Vegetables", "Konaev", 2), ("Nan Zauyty", "Bakery", "Almaty", 1),
]

# name, category, unit, price, supplier index (1-based), popularity weight, emoji
PRODUCTS = [
    ("Watermelon", "Fruits", "1 pc ~5 kg", 1900, 1, 9, "🍉"), ("Melon Torpeda", "Fruits", "1 pc ~3 kg", 2400, 1, 5, "🍈"),
    ("Apples Aport", "Fruits", "1 kg", 990, 3, 8, "🍎"), ("Bananas", "Fruits", "1 kg", 890, 18, 9, "🍌"),
    ("Oranges", "Fruits", "1 kg", 1190, 18, 5, "🍊"), ("Grapes", "Fruits", "1 kg", 1890, 3, 4, "🍇"),
    ("Tomatoes", "Vegetables", "1 kg", 1290, 12, 8, "🍅"), ("Cucumbers", "Vegetables", "1 kg", 990, 12, 8, "🥒"),
    ("Potatoes", "Vegetables", "1 kg", 290, 2, 7, "🥔"), ("Onions", "Vegetables", "1 kg", 250, 2, 6, "🧅"),
    ("Carrots", "Vegetables", "1 kg", 320, 19, 5, "🥕"), ("Bell Pepper", "Vegetables", "1 kg", 1590, 19, 3, "🫑"),
    ("Milk 2.5%", "Dairy", "1 L", 560, 4, 9, "🥛"), ("Kefir 3.2%", "Dairy", "1 L", 620, 5, 6, "🥛"),
    ("Kurt", "Dairy", "200 g", 990, 5, 3, "🧀"), ("Cheese Gouda", "Dairy", "300 g", 2190, 4, 4, "🧀"),
    ("Eggs C1", "Dairy", "10 pcs", 690, 15, 8, "🥚"), ("Bread Baton", "Bakery", "1 pc", 230, 6, 9, "🥖"),
    ("Tandyr Nan", "Bakery", "1 pc", 250, 20, 6, "🫓"), ("Baursak", "Bakery", "500 g", 1100, 20, 2, "🍩"),
    ("Chicken Fillet", "Meat", "1 kg", 2690, 16, 6, "🍗"), ("Beef Tenderloin", "Meat", "1 kg", 5990, 8, 3, "🥩"),
    ("Kazy", "Meat", "500 g", 5490, 8, 2, "🌭"), ("Salmon Steak", "Meat", "500 g", 6490, 9, 2, "🐟"),
    ("Water Tau 5L", "Drinks", "5 L", 690, 14, 6, "💧"), ("Apple Juice", "Drinks", "1 L", 790, 10, 4, "🧃"),
    ("Black Tea Pialka", "Drinks", "100 bags", 1490, 17, 4, "🍵"), ("Rice Lazer", "Grocery", "1 kg", 790, 11, 4, "🍚"),
    ("Buckwheat", "Grocery", "900 g", 590, 7, 3, "🌾"), ("Flour Altyn Dan", "Grocery", "2 kg", 690, 7, 3, "🌾"),
    ("Honey Esik", "Grocery", "500 g", 2990, 13, 2, "🍯"), ("Sunflower Oil", "Grocery", "1 L", 890, 11, 4, "🫙"),
]

FIRST = ["Aigerim", "Dias", "Madina", "Nurlan", "Aruzhan", "Yerlan", "Dana", "Timur", "Asel", "Alikhan",
         "Kamila", "Sanzhar", "Zhanna", "Bekzat", "Aliya", "Daulet", "Saule", "Arman", "Tomiris", "Ruslan",
         "Inkar", "Marat", "Ayana", "Yerzhan", "Diana", "Askar", "Moldir", "Islam", "Karina", "Olzhas",
         "Anel", "Nursultan", "Gulnaz", "Adil", "Dariga", "Erbol"]
LAST = ["Akhmetov", "Seitkali", "Nurlanov", "Bekov", "Omarov", "Sadykov", "Zhaksylyk", "Iskakov",
        "Tulegenov", "Abenov", "Kassymov", "Mukhametov", "Serikov", "Zhunusov", "Karimov", "Abdrakhmanov"]
DISTRICTS = ["Bostandyk", "Almaly", "Medeu", "Auezov", "Alatau", "Nauryzbay", "Turksib", "Zhetysu"]
STREETS = ["Abay ave", "Al-Farabi ave", "Tole bi st", "Satpaev st", "Dostyk ave", "Rozybakiev st", "Zhandosov st"]


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def fmt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def init_db(force=False):
    if os.path.exists(DB_PATH) and not force:
        return
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    rnd = random.Random(42)
    now = datetime.now().replace(microsecond=0)
    conn = connect()
    conn.executescript(SCHEMA)

    for i, (name, cat, city, lead) in enumerate(SUPPLIERS, 1):
        conn.execute("INSERT INTO suppliers VALUES (?,?,?,?,?,?,?)",
                     (i, name, cat, city, lead, f"+7 727 {rnd.randint(200,399)} {rnd.randint(10,99)} {rnd.randint(10,99)}",
                      round(rnd.uniform(3.8, 5.0), 1)))

    for i, (name, cat, unit, price, sup, _w, emoji) in enumerate(PRODUCTS, 1):
        cost = int(price * rnd.uniform(0.6, 0.75))
        min_stock = 10 if price > 3000 else 20
        conn.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (i, name, cat, unit, price, cost, 0, min_stock, sup, emoji))

    # customers: some active, some "sleeping" (stop ordering), some new
    customers = []
    used = set()
    for i in range(1, 37):
        while True:
            fn, ln = (("Aigerim", "Akhmetova") if i == 1 else (rnd.choice(FIRST), rnd.choice(LAST)))
            if (fn, ln) not in used:
                used.add((fn, ln)); break
        if ln.endswith("ov") and fn in ("Aigerim", "Madina", "Aruzhan", "Dana", "Asel", "Kamila", "Zhanna", "Aliya",
                                           "Saule", "Tomiris", "Inkar", "Ayana", "Diana", "Moldir", "Karina", "Anel",
                                           "Gulnaz", "Dariga"):
            ln = ln + "a"
        kind = "active" if i <= 22 else ("sleeping" if i <= 31 else "new")
        created = now - timedelta(days=rnd.randint(95, 400) if kind != "new" else rnd.randint(3, 20))
        email = f"{fn.lower()}.{ln.lower()}@mail.kz"
        conn.execute("INSERT INTO customers VALUES (?,?,?,?,?,?)",
                     (i, f"{fn} {ln}", f"+7 70{rnd.randint(0,9)} {rnd.randint(100,999)} {rnd.randint(10,99)} {rnd.randint(10,99)}",
                      email, rnd.choice(DISTRICTS), fmt(created)))
        customers.append((i, kind, created))

    # users: every customer can log in; plus staff and manager
    cust_pw = generate_password_hash("customer123")
    for cid, _k, _c in customers:
        row = conn.execute("SELECT name, email FROM customers WHERE id=?", (cid,)).fetchone()
        conn.execute("INSERT INTO users (email,password_hash,role,name,customer_id) VALUES (?,?,?,?,?)",
                     (row["email"], cust_pw, "customer", row["name"], cid))
    conn.execute("INSERT INTO users (email,password_hash,role,name) VALUES (?,?,?,?)",
                 ("staff@arbuz.kz", generate_password_hash("staff123"), "staff", "Warehouse Staff"))
    conn.execute("INSERT INTO users (email,password_hash,role,name) VALUES (?,?,?,?)",
                 ("manager@arbuz.kz", generate_password_hash("manager123"), "manager", "Store Manager"))

    # order history: 90 days, weekend peaks, slow growth
    weights = [p[5] for p in PRODUCTS]
    sold = [0] * len(PRODUCTS)
    for d in range(90, -1, -1):
        day = (now - timedelta(days=d)).replace(hour=0, minute=0, second=0)
        lam = 7 + (90 - d) * 0.05
        if day.weekday() >= 5:
            lam *= 1.45
        n_orders = max(1, int(rnd.gauss(lam, 1.5)))
        if d == 0:
            n_orders = min(n_orders, 5)
        for _ in range(n_orders):
            pool = [c for c in customers if c[2] < day and
                    (c[1] == "active" or (c[1] == "sleeping" and d > 40) or c[1] == "new")]
            if not pool:
                continue
            cid, kind, _ = rnd.choice(pool)
            if kind == "new" and rnd.random() < 0.7:
                continue
            created = day + timedelta(hours=rnd.randint(8, 21), minutes=rnd.randint(0, 59))
            if created > now:
                created = now - timedelta(minutes=rnd.randint(5, 90))
            k = rnd.randint(2, 6)
            picks = set()
            while len(picks) < k:
                picks.add(rnd.choices(range(len(PRODUCTS)), weights=weights)[0])
            items = []
            subtotal = 0
            for pi in picks:
                qty = rnd.choice([1, 1, 1, 2, 2, 3])
                price = PRODUCTS[pi][3]
                items.append((pi + 1, qty, price))
                subtotal += qty * price
                sold[pi] += qty
            fee = 0 if subtotal >= 10000 else 990
            if d >= 1:
                status = "Delivered"
            else:
                status = rnd.choice(["Paid", "Packing", "On the way"])
            cur = conn.execute(
                "INSERT INTO orders (customer_id,created_at,status,subtotal,discount,delivery_fee,total,payment_status,address,promo)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (cid, fmt(created), status, subtotal, 0, fee, subtotal + fee, "Paid (test)",
                 f"{rnd.choice(STREETS)} {rnd.randint(1,250)}, apt {rnd.randint(1,120)}", None))
            oid = cur.lastrowid
            conn.executemany("INSERT INTO order_items (order_id,product_id,qty,price) VALUES (?,?,?,?)",
                             [(oid, *it) for it in items])
            t = created
            for st in STATUSES[: STATUSES.index(status) + 1]:
                conn.execute("INSERT INTO order_events (order_id,status,at,by_user) VALUES (?,?,?,?)",
                             (oid, st, fmt(t), "system"))
                t += timedelta(minutes=rnd.randint(5, 40))

    # current stock: roughly 1-2 weeks of demand; a few items deliberately near/below minimum for the demo
    for i in range(len(PRODUCTS)):
        weekly = sold[i] / 13
        stock = int(weekly * rnd.uniform(1.2, 2.2)) + 10
        conn.execute("UPDATE products SET stock=? WHERE id=?", (stock, i + 1))
    conn.execute("UPDATE products SET stock=23 WHERE name='Watermelon'")      # demo: one order drops it under 20
    conn.execute("UPDATE products SET stock=14 WHERE name='Milk 2.5%'")       # already low
    conn.execute("UPDATE products SET stock=6 WHERE name='Salmon Steak'")     # already low

    # one open purchase order already in the pipeline
    conn.execute("INSERT INTO purchase_orders (supplier_id,product_id,qty,status,created_at,expected_at) VALUES (?,?,?,?,?,?)",
                 (4, 13, 60, "Ordered", fmt(now - timedelta(hours=5)), fmt(now + timedelta(days=1))))

    conn.executemany("INSERT INTO promotions (segment,code,percent,title,active) VALUES (?,?,?,?,?)", [
        ("Sleeping", "COMEBACK15", 15, "We miss you! 15% off your next order", 1),
        ("VIP", "VIPFREE", 0, "Free delivery for VIP customers", 1),
    ])
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db(force=True)
    print("Database created at", DB_PATH)
