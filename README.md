# Clothify - Web-Based Online Fashion Store

**Student Name**: ALAN JOSE P  
**Register No**: CCE25CD013  
**Topic**: Clothify  

Clothify is an end-to-end web-based online fashion storefront and management system built with **Django** (Python), SQLite3, and responsive custom Vanilla CSS with a glassmorphism theme.

---

## 🌟 Modules & Features

1. **User Authentication Module**: Secure registration, login, logout, and demo role switcher (Admin vs Customer).
2. **Product Management Module**: Admin CRUD operations (Add, Update, Delete clothing products, manage stock levels & sizes).
3. **Product Browsing & Cart Module**: Category filtering (Men, Women, Footwear, Accessories, Streetwear), search bar, price sorting, size selector, and shopping cart.
4. **Order Management Module**: Multi-step checkout, order status updates, and interactive order progress timeline (**Placed** → **Processing** → **Shipped** → **Delivered**).
5. **Payment Module**: Mock payment handling with transaction receipts (Card, UPI, PayPal, COD).
6. **Order History Module**: Customer profile order tracking and receipt viewing.
7. **Notification and Reporting Module**: Centralized Admin Dashboard with sales reporting metrics, Chart.js category graphs, low stock alerts, and toast notifications.

---

## 🚀 How to Run Locally

1. **Clone the repository**:
   ```bash
   git clone <YOUR-GITHUB-REPO-URL>
   cd Clothify
   ```

2. **Create and activate Python virtual environment**:
   ```bash
   python -m venv venv
   # On Windows PowerShell:
   .\venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install django
   ```

4. **Apply database migrations and seed demo data**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py seed_data
   ```

5. **Start Django server**:
   ```bash
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.

---

## 🔑 Demo Accounts

- **Admin Account**: `admin` / `admin123`
- **Customer Account**: `customer_demo` / `demo123`
