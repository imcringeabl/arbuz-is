# Arbuz IS — information system for Arbuz.kz

KBTU Final Exam Project. One web system with one shared SQLite database for Arbuz.kz (online grocery delivery, Almaty):
ERP, order process, supply chain, CRM, e-commerce, BI dashboard, AI demand forecast, 3 user roles.
All data is made up for the demo.

## How to open it

**Online:** open the Render link (see "Deploy"). It works on a phone and on a laptop.

**Locally:**
```bash
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000. On the first start the database `arbuz.db` is created and filled with demo data.
To rebuild the data from scratch, run `python db.py` or click **Products → Reset demo data** as the manager.

## Demo accounts

| Role | Email | Password | What they see |
|---|---|---|---|
| Customer | aigerim.akhmetova@mail.kz | customer123 | Shop, cart, test payment, order tracking |
| Customer (Sleeping segment, gets promo) | marat.zhaksylyk@mail.kz | customer123 | Same, with automatic 15% COMEBACK15 discount |
| Staff | staff@arbuz.kz | staff123 | Order process board, stock, receiving goods |
| Manager | manager@arbuz.kz | manager123 | Dashboard, supply chain, AI forecast, CRM, products, all orders |

Test card: `4242 4242 4242 4242` = success, `4000 0000 0000 0002` = declined. No real money is used.

## How to test it (the demo story)

1. **Manager** (laptop): open the Dashboard and note *Orders today* and *Low-stock products*.
2. **Customer** (phone): Shop → add **4 × Watermelon** → Cart → Checkout → pay with the test card.
3. The order page shows the status timeline. Watermelon stock dropped from 23 to 19, below the minimum of 20.
4. **Manager**: within 10 seconds the dashboard updates (orders and revenue today go up, low-stock count +1) and a yellow low-stock alert appears.
5. **Manager → Supply chain**: Watermelon shows a reorder suggestion calculated by the AI forecast. Click **Order**.
6. **Staff** → Order process: move the order Paid → Packing → On the way → Delivered. The customer's tracking page refreshes by itself.
7. **Staff → Stock**: click **Receive goods** on the purchase order. Stock goes back up and the alert disappears.
8. **Manager → CRM**: Aigerim's order appears in her order history. Log in as a Sleeping customer to see the automatic promo.

## What each requirement maps to

| Requirement | Where |
|---|---|
| Core data and ERP | `db.py` schema: customers, products, suppliers, orders, order_items, stock, purchase_orders. Checkout reduces stock; dashboard sums sales from the same tables. Manager → Products |
| Main business process | Statuses New → Paid → Packing → On the way → Delivered, each step logged in `order_events`. Staff → Order process |
| Supply chain | Low-stock alert (stock < minimum), reorder suggestion, purchase orders, supplier list with delivery times. Manager → Supply chain, Staff → Stock |
| CRM | Segments VIP / Regular / New / Sleeping, order history per customer, automatic 15% promo for Sleeping customers (free delivery for VIP). Manager → CRM |
| Customer screens | Shop, cart, test payment, order tracking. Mobile-first Bootstrap layout |
| Dashboard | 4 KPIs (revenue today, orders today, average order value, low-stock products), each with the decision it supports, plus charts. Live refresh |
| AI feature | `ai.py`: 7-day demand forecast per product (linear trend + day-of-week seasonality), accuracy checked on the last 7 days (MAE), feeds reorder quantities. Manager → AI forecast |
| Users and roles | Login with hashed passwords; customer / staff / manager see different menus and are blocked (403) from other pages |

Data volume: 36 customers, 32 products, 20 suppliers, ~870 orders over 90 days.

## Deploy (Render, free)

1. Push this folder to a GitHub repository.
2. On render.com: **New → Blueprint** → choose the repository. `render.yaml` sets everything up.
3. After the build, open the `https://arbuz-is-....onrender.com` link on any device.

The free plan sleeps after 15 minutes without visits: open the link ~1 minute before the defense. Demo data is rebuilt on each deploy.

## Project structure

```
app.py        routes for all roles, CRM segmentation, checkout, KPIs
ai.py         demand forecast and reorder logic
db.py         database schema and demo data generator
templates/    HTML pages (Bootstrap 5, Chart.js)
render.yaml   deploy config
```
