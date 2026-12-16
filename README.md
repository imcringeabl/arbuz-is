# Arbuz IS — information system for Arbuz.kz

KBTU Final Exam Project, Management Information Systems.

One working information system for **Arbuz.kz**, an online grocery delivery service in Almaty and Astana. Everything from the course lives in one web app with **one shared database**: ERP, order process, supply chain, CRM, online store, BI dashboard, AI demand forecast and 3 user roles. All data is made up for the demo.

**Live:** https://arbuz-is.onrender.com
**Slides:** shared separately as a 5-slide deck (company and problems, the system, competitors, 12-month plan).
**Team:** see [TEAM.md](TEAM.md).

## The problem it solves

The company says: work is slow, customers are not satisfied, competitors are growing. Our three problems and fixes:

| Problem | What the system does |
|---|---|
| Items run out after the order is paid | Every order reduces stock instantly; low-stock alert and AI reorder suggestion |
| Customers don’t know where their order is | Order process with 5 statuses and live tracking on the phone |
| Customers leave for competitors (Magnum Go, Wolt Market) | CRM segments and an automatic 15% promo for “sleeping” customers |

## How to open it

**Online:** open https://arbuz-is.onrender.com on a phone or a laptop. The free server sleeps after 15 minutes without visits, so open it about a minute before the demo.

**Locally:**
```bash
pip install -r requirements.txt
python app.py
```
Then open http://localhost:5000. On the first start the database `arbuz.db` is created and filled with demo data. To start over, run `python db.py` or log in as the manager and click **Products → Reset demo data**.

## Demo accounts

| Role | Email | Password | Sees |
|---|---|---|---|
| Customer | aigerim.akhmetova@mail.kz | customer123 | Shop, cart, test payment, order tracking |
| Customer in the “Sleeping” segment | marat.zhaksylyk@mail.kz | customer123 | The same, with the automatic 15% COMEBACK15 discount |
| Staff | staff@arbuz.kz | staff123 | Order process board, stock, receiving goods |
| Manager | manager@arbuz.kz | manager123 | Dashboard, supply chain, AI forecast, CRM, products, all orders |

Test cards: `4242 4242 4242 4242` pays, `4000 0000 0000 0002` is declined. No real money is used.

The home page opens the shop without logging in. A guest can browse and fill the cart; the system asks to log in or register only at checkout, and the cart is kept after login.

**Languages:** English, Russian and Kazakh. Switch with **EN / RU / KZ** in the top right corner; the choice is kept for the session. Product names, units, statuses and messages are translated too.

## How to test it (the demo story, about 5 minutes)

1. **Manager** (laptop): open **Dashboard**, note *Orders today* and *Products below minimum*.
2. **Customer** (phone): in **Shop** add **4 × Watermelon** → **Cart** → **Checkout** → pay with the test card.
3. The order page shows the status timeline. Watermelon stock goes from 23 to 19, below its minimum of 20.
4. **Manager:** within 10 seconds the dashboard updates (orders and revenue today go up, one more product below minimum) and the low-stock alert appears.
5. **Manager → Supply chain:** Watermelon has a reorder suggestion calculated from the AI forecast. Click **Order**.
6. **Staff → Order process:** move the order Paid → Packing → On the way → Delivered. The customer’s tracking page refreshes by itself.
7. **Staff → Stock:** click **Receive goods** on the purchase order. Stock goes back up and the alert disappears.
8. **Manager → CRM:** the new order is in the customer’s history. Log in as the Sleeping customer to see the automatic promo.

## Where each requirement is

| Requirement (course week) | In the system | Code |
|---|---|---|
| Core data and ERP (2, 5) | Customers, products, suppliers, orders, stock in one SQLite database; checkout reduces stock, dashboard sums sales | `db.py`, `checkout()` in `app.py`, Manager → Products |
| Main business process (10) | New → Paid → Packing → On the way → Delivered, every step logged with time and user | `order_next()`, Staff → Order process |
| Supply chain (3) | Low-stock alert, reorder suggestion, purchase orders, supplier list with delivery times | `supply()`, `create_po()`, `po_receive()` |
| CRM (4) | Segments VIP / Regular / New / Sleeping, order history per customer, automatic 15% promo for Sleeping, free delivery for VIP | `customer_stats()`, `price_cart()`, Manager → CRM |
| Customer screens (6) | Catalog with photos open to guests, cart with quantity stepper, login only at checkout, test payment, live order tracking; mobile layout; English, Russian and Kazakh | `shop()`, `cart()`, `checkout()`, `order_track()` |
| Dashboard (11) | Revenue today, orders today, average order, products below minimum, each with the decision it supports; 30-day revenue chart | `kpis()`, Manager → Dashboard |
| AI feature (13) | 7-day demand forecast per product (trend + weekday seasonality), accuracy checked on the last 7 days, feeds reorder quantities | `ai.py`, Manager → AI forecast |
| Users and roles (1) | Login with hashed passwords; customer, staff and manager see different screens and get “no access” elsewhere | `role_required()` in `app.py` |

**Data volume:** 36 customers, 32 products, 20 suppliers, about 870 orders over 90 days, 3 400+ order lines.

## Tech

Python 3, Flask, SQLite, NumPy for the forecast, Chart.js for charts, plain HTML and CSS. Deployed on Render (`render.yaml`).

```
app.py            routes for all roles, CRM segments, checkout, KPIs
ai.py             demand forecast and reorder logic
i18n.py           English, Russian and Kazakh interface texts
db.py             database schema and demo data
templates/        pages
static/           styles and product photos
render.yaml       deploy config
```

Product photos come from Wikipedia and Wikimedia Commons under free licences; sources are on the **Photo credits** page in the site footer.
