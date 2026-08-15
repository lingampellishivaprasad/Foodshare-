# FoodShare - Surplus Food Donation & Redistribution Platform

> **Tagline**: *"No good food should go to waste when someone nearby needs it."*  
> **Description**: FoodShare connects surplus food donors with verified NGOs and shelters while tracking the complete journey from donation to delivery with real-time freshness metrics, smart matching, and trust scores.

---

## 🚀 How to Run the Project Locally in VS Code (Windows)

Follow these simple steps to start the FoodShare prototype on your local Windows machine:

### Step 1: Open Terminal in VS Code
Open VS Code, navigate to the `FoodShare` directory:
```powershell
cd "c:\Users\MEDHA TRUST\Downloads\FOODSHARE\FoodShare"
```

### Step 2: Create Virtual Environment (Optional but Recommended)
```powershell
python -m venv venv
.\venv\Scripts\activate
```

### Step 3: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Initialize and Seed SQLite Database
To create tables and populate demo listings, run:
```powershell
python seed.py
```

### Step 5: Start the Flask Application
```powershell
python app.py
```

### Step 6: Open in Web Browser
Open your browser and visit:
👉 **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**

---

## 🔑 Demo Login Credentials

You can use the built-in quick shortcut buttons on the Login page or use these credentials:

| Role | Email | Password | Account Name |
| :--- | :--- | :--- | :--- |
| **Donor** | `donor@foodshare.org` | `donor123` | Green Harvest Kitchen |
| **NGO / Shelter** | `ngo@foodshare.org` | `ngo123` | Hope Shelter & Care |
| **NGO 2 (City Shelter)** | `cityshelter@foodshare.org` | `ngo123` | City Relief Foundation |
| **Delivery Partner** | `driver@foodshare.org` | `driver123` | Alex Delivery Express |
| **Admin** | `admin@foodshare.org` | `admin123` | System Administrator |

---

## ✨ Features Breakdown

### Fully Functional Features (Backed by SQLite Database & Flask APIs):
1. **Role-Based Authentication**: Hashed passwords (`werkzeug.security`), persistent Flask sessions, auto-redirect by role.
2. **Donor Dashboard**:
   - Create surplus food listings (`+ Create Donation` modal) with category, quantity, servings, preparation time, and spoilage window.
   - Database persistence: Saves directly into SQLite `donations` table as `AVAILABLE`.
   - Real-time donor trust score tracking (e.g. `93/100`) with audit reason log.
   - Digital Recognition Certificate generator (unlocked upon completing verified donations).
3. **NGO / Shelter Dashboard**:
   - Real-time surplus food feed with live search and multi-category filters.
   - Claim Food workflow: Updates donation status in DB to `CLAIMED` and assigns it to delivery pipeline.
   - Receiver Verification & Star Rating (1–5 stars + feedback text + photo URL). Updates donation status to `VERIFIED` and recalculates donor trust score.
4. **Smart Rule-Based Donor-NGO Matching**:
   - Scores donations dynamically based on urgency/freshness countdown, donor trust score, quantity, and shelter capacity.
5. **Delivery Partner Pipeline**:
   - Functional status pipeline buttons: `Accept Pickup` $\rightarrow$ `Confirm Pickup` (`PICKED_UP`) $\rightarrow$ `Start Delivery` (`IN_TRANSIT`) $\rightarrow$ `Near Destination` (`NEAR_DESTINATION`) $\rightarrow$ `Confirm Delivery` (`DELIVERED`).
   - Every status button updates SQLite database tables.
6. **Live Route Map Tracking**:
   - Interactive Leaflet.js map rendering Donor location, Driver location, and NGO destination with visual milestone indicators.
7. **Impact Analytics Dashboard**:
   - Calculates total meals supported, estimated kg food saved, CO2 emissions avoided, active verified shelters, and category distribution directly from SQLite SQL queries.
8. **Admin Verification Panel**:
   - Admin user can view all system users, approve or reject NGO shelter accounts, and view global activity logs.

### Simulated / Prototype Features:
1. **SMS OTP Verification**: Shows a simulated SMS notice banner with code `123456` during registration instead of requiring a paid third-party SMS API gateway key.
2. **GPS Coordinate Simulation**: Map rendering uses simulated Bangalore latitude/longitude coordinates to demonstrate movement without requiring hardware GPS devices.

---

## 📁 Project File Structure

```
FoodShare/
│
├── app.py                  # Core Flask server, routes, auth, session & APIs
├── db.py                   # SQLite database schema initialization
├── seed.py                 # Demo data populator script
├── requirements.txt        # Python dependencies (Flask, Werkzeug)
│
├── templates/
│   ├── base.html           # Master layout template with navbar, footer, alerts
│   ├── index.html          # Public landing page with role spotlights & food feed
│   ├── login.html          # Login page with demo credentials quick-fill
│   ├── register.html       # Registration page with simulated OTP modal
│   ├── donor.html          # Donor dashboard (Stats, Trust score, Create donation form)
│   ├── ngo.html            # NGO portal (Smart matching, Claim food, Receiver verification)
│   ├── delivery.html       # Delivery partner portal (Status update buttons pipeline)
│   ├── tracking.html       # Live map tracking route simulation (Leaflet.js)
│   ├── impact.html         # Impact analytics & carbon reduction metrics
│   ├── certificate.html    # Digital certificate view & printable award
│   └── admin.html          # System admin console (NGO verification)
│
├── static/
│   ├── css/
│   │   └── style.css       # Modern custom CSS design system
│   └── js/
│       └── app.js          # Interactive AJAX calls, countdown timers, search/filter
│
└── README.md               # Windows VS Code setup & documentation
```
