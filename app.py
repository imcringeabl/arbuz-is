"""Arbuz IS - one information system for Arbuz.kz (online grocery, Almaty).
ERP + order process + supply chain + CRM + e-commerce + BI dashboard + AI forecast, one shared DB."""
import os
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

import ai
from i18n import LANGS, translate, unit_tr
from db import STATUSES, connect, fmt, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

DELIVERY_FEE = 990
FREE_DELIVERY_FROM = 10000
VIP_SPEND = 300000          # spent in the last 90 days
SLEEPING_DAYS = 30
TEST_CARD_OK = "4242424242424242"
TEST_CARD_DECLINED = "4000000000000002"


# ---------------------------------------------------------------- helpers
def db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def now():
    return datetime.now().replace(microsecond=0)


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    if "user" not in g:
        g.user = db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return g.user


def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            u = current_user()
            if not u:
                return redirect(url_for("login", next=request.path))
            if u["role"] not in roles:
                abort(403)
            return fn(*a, **kw)
        return wrapper
    return deco


def lang():
    return session.get("lang", "en")


def _(text):
    return translate(text, lang())


def shopper_only(fn):
    """Shop and cart are open to guests and customers; staff and managers use their own pages."""
    @wraps(fn)
    def wrapper(*a, **kw):
        u = current_user()
        if u and u["role"] != "customer":
            abort(403)
        return fn(*a, **kw)
    return wrapper


@app.route("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
    back = request.referrer or url_for("index")
    return redirect(back)


@app.before_request
def csrf_protect():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        if request.form.get("csrf") != session["csrf"]:
            abort(400, "Invalid CSRF token")


@app.context_processor
def inject():
    u = current_user()
    low = 0
    if u and u["role"] in ("staff", "manager"):
        low = db().execute("SELECT COUNT(*) FROM products WHERE stock < min_stock").fetchone()[0]
    cart_count = sum(session.get("cart", {}).values())
    return {
        "me": u, "low_count": low, "cart_count": cart_count, "STATUSES": STATUSES,
        "_": _, "lang": lang(), "LANGS": LANGS,
        "csrf": lambda: Markup(f'<input type="hidden" name="csrf" value="{session.get("csrf", "")}">'),
    }


IMG_DIR = os.path.join(os.path.dirname(__file__), "static", "img", "products")


def product_slug(name):
    return name.lower().replace(" ", "-").replace("%", "").replace(".", "")


@app.template_global()
def product_img(name):
    fn = product_slug(name) + ".jpg"
    if os.path.exists(os.path.join(IMG_DIR, fn)):
        return url_for("static", filename="img/products/" + fn)
    return None


@app.route("/credits")
def credits():
    import json
    path = os.path.join(IMG_DIR, "credits.json")
    data = json.load(open(path)) if os.path.exists(path) else {}
    return render_template("credits.html", data=sorted(data.items()))


@app.template_filter("unit")
def unit_filter(v):
    return unit_tr(v, lang())


@app.template_filter("kzt")
def kzt(v):
    return f"{int(v or 0):,}".replace(",", " ") + " ₸"


def customer_stats(conn, customer_id=None):
    """CRM: per-customer totals + segment. Segments: VIP / Regular / New / Sleeping."""
    since90 = fmt(now() - timedelta(days=90))
    q = ("SELECT c.*, COUNT(o.id) n_orders, COALESCE(SUM(o.total),0) spent, MAX(o.created_at) last_order, "
         "COALESCE(SUM(CASE WHEN o.created_at >= ? THEN o.total END),0) spent90 "
         "FROM customers c LEFT JOIN orders o ON o.customer_id=c.id ")
    args = [since90]
    if customer_id:
        q += "WHERE c.id=? "
        args.append(customer_id)
    q += "GROUP BY c.id ORDER BY spent DESC"
    out = []
    for r in conn.execute(q, args):
        d = dict(r)
        created = datetime.fromisoformat(d["created_at"])
        last = datetime.fromisoformat(d["last_order"]) if d["last_order"] else None
        if last and (now() - last).days >= SLEEPING_DAYS:
            seg = "Sleeping"
        elif d["n_orders"] <= 1 or (now() - created).days <= 30:
            seg = "New"
        elif d["spent90"] >= VIP_SPEND:
            seg = "VIP"
        else:
            seg = "Regular"
        d["segment"] = seg
        d["days_since"] = (now() - last).days if last else None
        out.append(d)
    return out


def segment_of(customer_id):
    if not customer_id:
        return None
    return customer_stats(db(), customer_id)[0]["segment"]


def active_promo(segment):
    return db().execute("SELECT * FROM promotions WHERE segment=? AND active=1", (segment,)).fetchone()


def price_cart(cart, customer_id):
    """Returns cart lines and totals with automatic CRM promo applied."""
    lines = []
    subtotal = 0
    for pid, qty in cart.items():
        p = db().execute("SELECT * FROM products WHERE id=?", (int(pid),)).fetchone()
        if not p:
            continue
        lines.append({"p": p, "qty": qty, "sum": p["price"] * qty, "ok": qty <= p["stock"]})
        subtotal += p["price"] * qty
    seg = segment_of(customer_id)
    promo = active_promo(seg)
    discount = subtotal * promo["percent"] // 100 if promo and promo["percent"] else 0
    fee = 0 if subtotal == 0 or subtotal >= FREE_DELIVERY_FROM else DELIVERY_FEE
    if promo and promo["segment"] == "VIP":
        fee = 0
    return {"lines": lines, "subtotal": subtotal, "discount": discount, "fee": fee,
            "total": subtotal - discount + fee, "segment": seg, "promo": promo}


def add_event(order_id, status, by):
    db().execute("INSERT INTO order_events (order_id,status,at,by_user) VALUES (?,?,?,?)",
                 (order_id, status, fmt(now()), by))


# ---------------------------------------------------------------- auth
@app.route("/")
def index():
    u = current_user()
    if not u:
        return redirect(url_for("shop"))
    return redirect(url_for({"customer": "shop", "staff": "staff_orders", "manager": "dashboard"}[u["role"]]))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE email=?", (request.form["email"].strip().lower(),)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            keep = {k: session[k] for k in ("csrf", "cart", "lang") if k in session}
            session.clear()
            session.update(keep)
            session["uid"] = u["id"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("index"))
        flash(_("Wrong email or password"), "danger")
    if request.args.get("next", "").startswith("/checkout"):
        flash(_("Log in or create an account to finish your order. Your cart is saved."), "info")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        email = f["email"].strip().lower()
        if db().execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            flash(_("This email is already registered"), "danger")
            return render_template("register.html")
        cur = db().execute("INSERT INTO customers (name,phone,email,district,created_at) VALUES (?,?,?,?,?)",
                           (f["name"].strip(), f["phone"].strip(), email, f["district"], fmt(now())))
        db().execute("INSERT INTO users (email,password_hash,role,name,customer_id) VALUES (?,?,?,?,?)",
                     (email, generate_password_hash(f["password"]), "customer", f["name"].strip(), cur.lastrowid))
        db().commit()
        flash(_("Account created, please log in"), "success")
        return redirect(url_for("login", next=request.args.get("next", "")) if request.args.get("next") else url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    keep_lang = session.get("lang")
    session.clear()
    if keep_lang:
        session["lang"] = keep_lang
    return redirect(url_for("shop"))


# ---------------------------------------------------------------- customer: e-commerce
@app.route("/shop")
@shopper_only
def shop():
    cat = request.args.get("cat", "")
    q = request.args.get("q", "").strip()
    sql, args = "SELECT * FROM products WHERE 1=1", []
    if cat:
        sql += " AND category=?"; args.append(cat)
    if q:
        sql += " AND name LIKE ?"; args.append(f"%{q}%")
    products = db().execute(sql + " ORDER BY category, name", args).fetchall()
    cats = [r[0] for r in db().execute("SELECT DISTINCT category FROM products ORDER BY category")]
    u = current_user()
    seg = segment_of(u["customer_id"]) if u else None
    return render_template("shop.html", products=products, cats=cats, cat=cat, q=q,
                           promo=active_promo(seg), segment=seg)


@app.post("/cart/add/<int:pid>")
@shopper_only
def cart_add(pid):
    cart = session.get("cart", {})
    p = db().execute("SELECT stock FROM products WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    qty = cart.get(str(pid), 0) + int(request.form.get("qty", 1))
    if qty > p["stock"]:
        flash(_("Only {n} left in stock").format(n=p["stock"]), "warning")
        qty = p["stock"]
    if qty <= 0:
        cart.pop(str(pid), None)
    else:
        cart[str(pid)] = qty
    session["cart"] = cart
    back = (request.referrer or url_for("shop")).split("#")[0]
    return redirect(back + f"#p{pid}" if "/shop" in back else back)


@app.route("/cart")
@shopper_only
def cart():
    u = current_user()
    c = price_cart(session.get("cart", {}), u["customer_id"] if u else None)
    return render_template("cart.html", c=c)


@app.route("/checkout", methods=["GET", "POST"])
@role_required("customer")
def checkout():
    cart_ = session.get("cart", {})
    if not cart_:
        return redirect(url_for("shop"))
    u = current_user()
    c = price_cart(cart_, u["customer_id"])
    if request.method == "POST":
        card = request.form.get("card", "").replace(" ", "")
        if any(not l["ok"] for l in c["lines"]):
            flash(_("Some items are no longer in stock, please update your cart"), "danger")
            return redirect(url_for("cart"))
        if card == TEST_CARD_DECLINED or card != TEST_CARD_OK:
            flash(_("Payment declined (test mode). Use card 4242 4242 4242 4242"), "danger")
            return render_template("checkout.html", c=c)
        conn = db()
        cur = conn.execute(
            "INSERT INTO orders (customer_id,created_at,status,subtotal,discount,delivery_fee,total,payment_status,address,promo)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (u["customer_id"], fmt(now()), "Paid", c["subtotal"], c["discount"], c["fee"], c["total"],
             "Paid (test)", request.form["address"].strip(), c["promo"]["code"] if c["promo"] else None))
        oid = cur.lastrowid
        for l in c["lines"]:
            conn.execute("INSERT INTO order_items (order_id,product_id,qty,price) VALUES (?,?,?,?)",
                         (oid, l["p"]["id"], l["qty"], l["p"]["price"]))
            # ERP: the new order immediately reduces stock
            conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", (l["qty"], l["p"]["id"]))
        add_event(oid, "New", u["name"])
        add_event(oid, "Paid", "payment gateway (test)")
        conn.commit()
        session["cart"] = {}
        flash(_("Payment successful! Your order is confirmed."), "success")
        return redirect(url_for("order_track", oid=oid))
    return render_template("checkout.html", c=c)


@app.route("/my-orders")
@role_required("customer")
def my_orders():
    orders = db().execute("SELECT * FROM orders WHERE customer_id=? ORDER BY created_at DESC",
                          (current_user()["customer_id"],)).fetchall()
    return render_template("my_orders.html", orders=orders)


@app.route("/order/<int:oid>")
@role_required("customer", "staff", "manager")
def order_track(oid):
    o = db().execute("SELECT o.*, c.name cname, c.phone FROM orders o JOIN customers c ON c.id=o.customer_id "
                     "WHERE o.id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    u = current_user()
    if u["role"] == "customer" and o["customer_id"] != u["customer_id"]:
        abort(403)
    items = db().execute("SELECT oi.*, p.name, p.emoji FROM order_items oi JOIN products p ON p.id=oi.product_id "
                         "WHERE order_id=?", (oid,)).fetchall()
    events = {e["status"]: e for e in db().execute("SELECT * FROM order_events WHERE order_id=? ORDER BY id", (oid,))}
    return render_template("order.html", o=o, items=items, events=events)


@app.route("/api/order/<int:oid>/status")
@role_required("customer", "staff", "manager")
def order_status_api(oid):
    o = db().execute("SELECT status, customer_id FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    u = current_user()
    if u["role"] == "customer" and o["customer_id"] != u["customer_id"]:
        abort(403)
    return jsonify(status=o["status"])


# ---------------------------------------------------------------- staff: process + stock
@app.route("/staff/orders")
@role_required("staff", "manager")
def staff_orders():
    board = {s: [] for s in STATUSES[1:4]}
    for o in db().execute("SELECT o.*, c.name cname, (SELECT SUM(qty) FROM order_items WHERE order_id=o.id) n "
                          "FROM orders o JOIN customers c ON c.id=o.customer_id "
                          "WHERE status IN ('Paid','Packing','On the way') ORDER BY created_at"):
        board[o["status"]].append(o)
    delivered = db().execute("SELECT o.*, c.name cname FROM orders o JOIN customers c ON c.id=o.customer_id "
                             "WHERE status='Delivered' ORDER BY created_at DESC LIMIT 10").fetchall()
    return render_template("staff_orders.html", board=board, delivered=delivered)


@app.post("/staff/orders/<int:oid>/next")
@role_required("staff", "manager")
def order_next(oid):
    o = db().execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    i = STATUSES.index(o["status"])
    if i < len(STATUSES) - 1:
        nxt = STATUSES[i + 1]
        db().execute("UPDATE orders SET status=? WHERE id=?", (nxt, oid))
        add_event(oid, nxt, current_user()["name"])
        db().commit()
        flash(_("Order #{id} moved to {status}").format(id=oid, status=_(nxt)), "success")
    return redirect(request.referrer or url_for("staff_orders"))


@app.route("/stock")
@role_required("staff", "manager")
def stock():
    products = db().execute("SELECT p.*, s.name supplier, s.lead_days FROM products p "
                            "JOIN suppliers s ON s.id=p.supplier_id ORDER BY (p.stock*1.0/p.min_stock), p.name").fetchall()
    pos = db().execute("SELECT po.*, p.name pname, p.emoji, s.name sname FROM purchase_orders po "
                       "JOIN products p ON p.id=po.product_id JOIN suppliers s ON s.id=po.supplier_id "
                       "ORDER BY po.status='Received', po.created_at DESC LIMIT 30").fetchall()
    return render_template("stock.html", products=products, pos=pos)


@app.post("/po/<int:po_id>/receive")
@role_required("staff", "manager")
def po_receive(po_id):
    po = db().execute("SELECT * FROM purchase_orders WHERE id=? AND status='Ordered'", (po_id,)).fetchone()
    if po:
        db().execute("UPDATE products SET stock = stock + ? WHERE id=?", (po["qty"], po["product_id"]))
        db().execute("UPDATE purchase_orders SET status='Received' WHERE id=?", (po_id,))
        db().commit()
        flash(_("Received {n} units, stock updated").format(n=po["qty"]), "success")
    return redirect(request.referrer or url_for("stock"))


# ---------------------------------------------------------------- manager: ERP, supply chain, CRM, BI, AI
@app.route("/manager/dashboard")
@role_required("manager")
def dashboard():
    return render_template("dashboard.html", k=kpis())


def kpis():
    conn = db()
    today = now().date().isoformat()
    d30 = (now() - timedelta(days=30)).date().isoformat()
    rev_today, n_today = conn.execute("SELECT COALESCE(SUM(total),0), COUNT(*) FROM orders WHERE date(created_at)=?",
                                      (today,)).fetchone()
    rev30, n30 = conn.execute("SELECT COALESCE(SUM(total),0), COUNT(*) FROM orders WHERE date(created_at)>=?",
                              (d30,)).fetchone()
    in_progress = conn.execute("SELECT COUNT(*) FROM orders WHERE status IN ('Paid','Packing','On the way')").fetchone()[0]
    low = conn.execute("SELECT name, stock, min_stock, emoji FROM products WHERE stock < min_stock ORDER BY stock").fetchall()
    days = [(now().date() - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    rev_map = {r[0]: r[1] for r in conn.execute(
        "SELECT date(created_at) d, SUM(total) FROM orders WHERE date(created_at)>=? GROUP BY d", (days[0],))}
    cats = conn.execute("SELECT p.category, SUM(oi.qty*oi.price) s FROM order_items oi JOIN products p ON p.id=oi.product_id "
                        "JOIN orders o ON o.id=oi.order_id WHERE date(o.created_at)>=? GROUP BY p.category ORDER BY s DESC",
                        (d30,)).fetchall()
    segs = {}
    for c in customer_stats(conn):
        segs[c["segment"]] = segs.get(c["segment"], 0) + 1
    return {
        "rev_today": rev_today, "n_today": n_today, "rev30": rev30, "n30": n30,
        "aov": rev30 // n30 if n30 else 0, "in_progress": in_progress, "low": low,
        "days": days, "rev_series": [rev_map.get(d, 0) for d in days],
        "cat_labels": [c[0] for c in cats], "cat_values": [c[1] for c in cats],
        "seg_labels": list(segs), "seg_values": list(segs.values()),
    }


@app.route("/api/kpis")
@role_required("manager")
def kpis_api():
    k = kpis()
    k["low"] = [dict(r, name=_(r["name"])) for r in k["low"]]
    return jsonify(k)


@app.route("/manager/products", methods=["GET", "POST"])
@role_required("manager")
def products():
    conn = db()
    if request.method == "POST":
        f = request.form
        if f.get("id"):
            conn.execute("UPDATE products SET price=?, min_stock=? WHERE id=?",
                         (int(f["price"]), int(f["min_stock"]), int(f["id"])))
            flash(_("Product updated"), "success")
        else:
            conn.execute("INSERT INTO products (name,category,unit,price,cost,stock,min_stock,supplier_id,emoji) "
                         "VALUES (?,?,?,?,?,?,?,?,?)",
                         (f["name"], f["category"], f["unit"], int(f["price"]), int(int(f["price"]) * 0.7),
                          int(f["stock"]), int(f["min_stock"]), int(f["supplier_id"]), f.get("emoji") or "🛒"))
            flash(_("Product added"), "success")
        conn.commit()
        return redirect(url_for("products"))
    rows = conn.execute("""SELECT p.*, s.name supplier,
        COALESCE((SELECT SUM(oi.qty) FROM order_items oi JOIN orders o ON o.id=oi.order_id
                  WHERE oi.product_id=p.id AND date(o.created_at)>=date('now','localtime','-30 day')),0) sold30,
        COALESCE((SELECT SUM(oi.qty*oi.price) FROM order_items oi WHERE oi.product_id=p.id),0) revenue
        FROM products p JOIN suppliers s ON s.id=p.supplier_id ORDER BY p.category, p.name""").fetchall()
    suppliers = conn.execute("SELECT id, name FROM suppliers ORDER BY name").fetchall()
    cats = [r[0] for r in conn.execute("SELECT DISTINCT category FROM products ORDER BY category")]
    return render_template("products.html", rows=rows, suppliers=suppliers, cats=cats)


@app.route("/manager/supply")
@role_required("manager")
def supply():
    fc = ai.forecast(db())
    suppliers = db().execute("""SELECT s.*, COUNT(p.id) n_products FROM suppliers s
        LEFT JOIN products p ON p.supplier_id=s.id GROUP BY s.id ORDER BY s.lead_days, s.name""").fetchall()
    return render_template("supply.html", fc=fc, suppliers=suppliers)


@app.post("/manager/po")
@role_required("manager")
def create_po():
    pid, qty = int(request.form["product_id"]), int(request.form["qty"])
    p = db().execute("SELECT p.*, s.lead_days FROM products p JOIN suppliers s ON s.id=p.supplier_id WHERE p.id=?",
                     (pid,)).fetchone()
    if not p or qty <= 0:
        abort(400)
    db().execute("INSERT INTO purchase_orders (supplier_id,product_id,qty,status,created_at,expected_at) VALUES (?,?,?,?,?,?)",
                 (p["supplier_id"], pid, qty, "Ordered", fmt(now()), fmt(now() + timedelta(days=p["lead_days"]))))
    db().commit()
    flash(_("Purchase order created: {qty} × {name}, arrives in {days} d").format(qty=qty, name=_(p["name"]), days=p["lead_days"]), "success")
    return redirect(request.referrer or url_for("supply"))


@app.route("/manager/forecast")
@role_required("manager")
def forecast_page():
    fc = ai.forecast(db())
    pid = int(request.args.get("pid", fc[0]["id"]))
    chart = ai.forecast_one(db(), pid)
    sel = next(r for r in fc if r["id"] == pid)
    return render_template("forecast.html", fc=sorted(fc, key=lambda r: -r["forecast_7d"]), chart=chart, sel=sel)


@app.route("/manager/crm")
@role_required("manager")
def crm():
    seg = request.args.get("seg", "")
    stats = customer_stats(db())
    counts = {}
    for c in stats:
        counts[c["segment"]] = counts.get(c["segment"], 0) + 1
    rows = [c for c in stats if not seg or c["segment"] == seg]
    promos = db().execute("SELECT * FROM promotions").fetchall()
    usage = {r[0]: (r[1], r[2]) for r in db().execute(
        "SELECT promo, COUNT(*), COALESCE(SUM(discount),0) FROM orders WHERE promo IS NOT NULL GROUP BY promo")}
    return render_template("crm.html", rows=rows, counts=counts, seg=seg, promos=promos, usage=usage)


@app.post("/manager/promo/<int:pid>/toggle")
@role_required("manager")
def promo_toggle(pid):
    db().execute("UPDATE promotions SET active = 1 - active WHERE id=?", (pid,))
    db().commit()
    return redirect(url_for("crm"))


@app.route("/manager/customer/<int:cid>")
@role_required("manager")
def customer_detail(cid):
    st = customer_stats(db(), cid)
    if not st:
        abort(404)
    orders = db().execute("SELECT * FROM orders WHERE customer_id=? ORDER BY created_at DESC", (cid,)).fetchall()
    fav = db().execute("SELECT p.name, p.emoji, SUM(oi.qty) q FROM order_items oi JOIN orders o ON o.id=oi.order_id "
                       "JOIN products p ON p.id=oi.product_id WHERE o.customer_id=? GROUP BY p.id ORDER BY q DESC LIMIT 5",
                       (cid,)).fetchall()
    return render_template("customer.html", c=st[0], orders=orders, fav=fav)


@app.route("/manager/orders")
@role_required("manager")
def all_orders():
    status = request.args.get("status", "")
    sql = "SELECT o.*, c.name cname FROM orders o JOIN customers c ON c.id=o.customer_id"
    args = []
    if status:
        sql += " WHERE status=?"; args.append(status)
    rows = db().execute(sql + " ORDER BY o.created_at DESC LIMIT 200", args).fetchall()
    return render_template("orders.html", rows=rows, status=status)


@app.post("/manager/reset-demo")
@role_required("manager")
def reset_demo():
    init_db(force=True)
    session.clear()
    flash(_("Demo data was reset"), "info")
    return redirect(url_for("login"))


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", msg=_("You don't have access to this page.")), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", msg=_("Page not found.")), 404


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
