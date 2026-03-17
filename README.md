# 🚗 DriveEase — Premium Car Rental Web App

A full-stack car rental application built with **Python Flask**, **MySQL**, and **Vanilla JavaScript**. Features online payment simulation, Google Maps live pickup location, admin panel, user reviews, and more.

---

## 📁 Project Structure

```
carrental/
├── backend/
│   ├── app.py                ← Flask REST API (all routes + logic)
│   ├── schema.sql            ← MySQL database schema + migrations
│   ├── requirements.txt      ← Python dependencies
│   ├── fix_columns.sql       ← One-time column fix script
│   └── README.md             ← This file
└── templates/
    └── index.html            ← Complete Single Page App (HTML + CSS + JS)
```

---

## ⚙️ Tech Stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.x · Flask · Flask-CORS     |
| Database   | MySQL 5.7+ / 8.0+                   |
| Auth       | JWT (PyJWT) · bcrypt                |
| Frontend   | HTML5 · CSS3 · Vanilla JavaScript   |
| Maps       | Google Maps Embed · Leaflet.js      |
| Geocoding  | OpenStreetMap Nominatim (free)      |
| Fonts      | Google Fonts (Syne, DM Sans)        |
| Icons      | Font Awesome 6                      |

---

## 🚀 Setup & Installation

### 1. Clone / unzip the project
```bash
# Place the project folder wherever you want
cd carrental/backend
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Create the MySQL database
```bash
mysql -u root -p -e "CREATE DATABASE car_rental_db;"
mysql -u root -p car_rental_db < schema.sql
```

### 4. Set your database password
Open `backend/app.py` and update line ~23:
```python
DB = {
    'host':     'localhost',
    'user':     'root',
    'password': 'YOUR_MYSQL_PASSWORD',   # ← change this
    'database': 'car_rental_db'
}
```

### 5. Run the server
```bash
python app.py
```

### 6. Open in browser
```
http://localhost:5000
```

> **Health check:** `http://localhost:5000/api/health` — should return `{"status": "ok", "db": "connected"}`

---

## 🔑 Default Login Credentials

| Role  | Email                   | Password  |
|-------|-------------------------|-----------|
| Admin | admin@driveease.com     | admin123  |
| User  | Register a new account  | your own  |

---

## ✅ Features

### 🌐 Public (No Login Required)
- Homepage with hero section, features and statistics
- View all customer reviews and ratings

### 👤 User Features
- Register and login (JWT authentication)
- Browse available cars with filters (fuel type, price range, availability)
- Click pickup location to see **Google Maps** with live navigation
- Book a car with date picker and automatic price calculation
- **Online Payment** — 3-step payment flow:
  - Credit / Debit Card
  - UPI (e.g. name@upi)
  - Net Banking (8 major Indian banks)
  - Wallet (Paytm, PhonePe, Google Pay)
- View all bookings in **My Rentals** with:
  - Car photo, dates, duration, total paid, payment method
  - **Google Maps Directions** button for pickup location
  - **Write Review** with 1–5 star rating + comment
- Payment ID shown on each booking for reference

### 🛠️ Admin Features
- **Add Car** — full form with:
  - Smart city autocomplete (50 Indian cities + Nominatim geocoding)
  - Live map preview with draggable marker to set exact pickup spot
  - Image upload from device (Base64) or paste URL
- **Edit Car** — edit any car's information including location and image
- **Manage Cars** — table view with total rentals count, availability status, edit and delete
- **All Rentals** — every booking with customer name, email, car, dates, total, payment method
- **User Feedback** — all reviews with star ratings, comments, and customer details

---

## 🗺️ Google Maps Features

### For Users
| Where | What |
|-------|------|
| Car cards | Blue **G** icon + click to open Google Maps modal |
| Map modal | Live Google Maps embed + **Get Directions** button (opens navigation) + **View on Google Maps** link + GPS coordinates with copy button |
| Booking modal | Mini Google Maps embed showing pickup + **Get Directions** link |
| My Rentals | **Directions** button on each rental card |

### For Admin
| Where | What |
|-------|------|
| Add Car form | City autocomplete dropdown (instant for 50 cities, Nominatim for others) |
| Add Car form | Live Leaflet map preview with **draggable marker** to fine-tune exact spot |
| Edit Car form | Same autocomplete + map preview, pre-loaded with existing coordinates |
| Manage Cars table | 📍 map button on each row |

> **No API key needed** — Google Maps embeds and direction links are free. Leaflet + OpenStreetMap + Nominatim are fully open source.

---

## 📡 API Endpoints

### Auth
| Method | Endpoint        | Auth  | Description             |
|--------|-----------------|-------|-------------------------|
| POST   | /api/register   | None  | Create user/admin account |
| POST   | /api/login      | None  | Login → returns JWT token |

### Cars
| Method | Endpoint                    | Auth  | Description              |
|--------|-----------------------------|-------|--------------------------|
| GET    | /api/cars                   | None  | All cars with status     |
| GET    | /api/admin/cars             | Admin | Cars + rental counts     |
| POST   | /api/admin/cars             | Admin | Add a new car            |
| PUT    | /api/admin/cars/:id         | Admin | Edit car details         |
| DELETE | /api/admin/cars/:id         | Admin | Delete a car             |

### Booking & Payment
| Method | Endpoint                    | Auth  | Description                        |
|--------|-----------------------------|-------|------------------------------------|
| POST   | /api/payment/initiate       | User  | Validate booking + get payment ID  |
| POST   | /api/payment/confirm        | User  | Confirm payment + create rental    |
| POST   | /api/rent                   | User  | Legacy direct booking              |
| GET    | /api/my-rentals             | User  | All rentals for logged-in user     |
| GET    | /api/admin/rentals          | Admin | All rentals across all users       |

### Reviews
| Method | Endpoint                    | Auth  | Description              |
|--------|-----------------------------|-------|--------------------------|
| POST   | /api/feedback               | User  | Submit a review          |
| GET    | /api/feedback               | None  | Public reviews (latest 50)|
| GET    | /api/admin/feedback         | Admin | All reviews with details |

### Utility
| Method | Endpoint    | Auth | Description          |
|--------|-------------|------|----------------------|
| GET    | /api/health | None | DB connectivity check |

---

## 🗄️ Database Schema

### `users`
| Column     | Type                  | Description                |
|------------|-----------------------|----------------------------|
| id         | INT AUTO_INCREMENT PK |                            |
| name       | VARCHAR(100)          |                            |
| email      | VARCHAR(150) UNIQUE   |                            |
| password   | VARCHAR(255)          | bcrypt hashed              |
| role       | ENUM(user, admin)     | Default: user              |
| created_at | TIMESTAMP             |                            |

### `cars`
| Column          | Type                                    | Description              |
|-----------------|-----------------------------------------|--------------------------|
| id              | INT AUTO_INCREMENT PK                   |                          |
| brand           | VARCHAR(100)                            | e.g. Toyota              |
| model           | VARCHAR(100)                            | e.g. Camry               |
| year            | INT                                     |                          |
| price_per_day   | DECIMAL(10,2)                           | In Indian Rupees         |
| pickup_location | VARCHAR(200)                            | City name                |
| lat             | DECIMAL(10,7)                           | GPS latitude             |
| lng             | DECIMAL(10,7)                           | GPS longitude            |
| fuel_type       | ENUM(Petrol, Diesel, Electric, Hybrid)  |                          |
| seats           | INT                                     | Default: 5               |
| image_url       | LONGTEXT                                | URL or Base64 string     |
| description     | TEXT                                    |                          |
| available       | BOOLEAN                                 | Default: TRUE            |
| created_at      | TIMESTAMP                               |                          |

### `rentals`
| Column         | Type                                  | Description              |
|----------------|---------------------------------------|--------------------------|
| id             | INT AUTO_INCREMENT PK                 |                          |
| user_id        | INT FK → users.id                     |                          |
| car_id         | INT FK → cars.id                      |                          |
| start_date     | DATE                                  |                          |
| end_date       | DATE                                  |                          |
| total_price    | DECIMAL(10,2)                         |                          |
| payment_id     | VARCHAR(100)                          | e.g. PAY_ABC123XYZ       |
| payment_method | VARCHAR(50)                           | card / upi / netbanking  |
| status         | ENUM(active, completed, cancelled)    | Default: active          |
| created_at     | TIMESTAMP                             |                          |

### `feedback`
| Column     | Type                  | Description                        |
|------------|-----------------------|------------------------------------|
| id         | INT AUTO_INCREMENT PK |                                    |
| user_id    | INT FK → users.id     |                                    |
| rental_id  | INT FK → rentals.id   |                                    |
| rating     | INT (1–5)             |                                    |
| comment    | TEXT                  |                                    |
| created_at | TIMESTAMP             |                                    |

> **Unique constraint:** One review per rental per user — no duplicate reviews.

---

## 🔐 Security

| Feature                  | Implementation                              |
|--------------------------|---------------------------------------------|
| Password storage         | bcrypt with random salt (never plain text)  |
| Authentication           | JWT tokens, expire after 24 hours           |
| Role protection          | `@auth` and `@admin` decorators on routes   |
| SQL injection prevention | Parameterised queries (`%s` placeholders)   |
| CORS                     | Flask-CORS with explicit allowed headers    |

---

## 💳 Payment Flow

Payment is **simulated** (no real gateway). The flow is:

```
User clicks "Rent Now"
    → Selects dates, sees price breakdown + mini Google Map
    → Clicks "Proceed to Payment"
    → Chooses method (Card / UPI / Net Banking / Wallet)
    → Enters details (validated on frontend)
    → POST /api/payment/initiate  → gets payment_id
    → 1.5s processing animation
    → POST /api/payment/confirm   → rental created in DB
    → Success screen with Booking ID + Payment ID
```

To integrate a real gateway (Razorpay / PayU):
1. Replace `POST /api/payment/initiate` with the gateway's order creation API
2. Replace `POST /api/payment/confirm` with the gateway's payment verification

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---------|-----|
| `NameError: UPLOAD_FOLDER` | Pull latest `app.py` — this was fixed |
| `1406 Data too long` on image | Run `fix_columns.sql` to change image_url to LONGTEXT |
| `1054 Unknown column` error | Run `schema.sql` again or `fix_columns.sql` |
| Maps not showing | Cars need `lat`/`lng` values — set via Add Car or Edit Car |
| Port 5000 already in use | `python app.py` uses port 5000; kill existing process first |
| CORS errors in browser | Make sure Flask is running and CORS headers are set |

---

## 📦 Dependencies

```
flask==3.0.0
flask-cors==4.0.0
mysql-connector-python==8.2.0
bcrypt==4.1.1
PyJWT==2.8.0
Werkzeug==3.0.1
```

Install all with:
```bash
pip install -r requirements.txt
```

---

## 📝 Notes

- Images are stored as **Base64** in the database (`LONGTEXT` column). For production, use cloud storage (AWS S3, Cloudinary) and store only the URL.
- The payment system is a **simulation** — no real money is charged. Integrate Razorpay or PayU for production.
- Google Maps embed and directions links work without an API key for standard usage. For high traffic, a Google Maps API key may be required.
- The app runs on `http://localhost:5000` in development. For production, use **Gunicorn + Nginx**.

---

*Built with ❤️ — DriveEase Car Rental*
