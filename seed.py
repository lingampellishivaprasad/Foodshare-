import sqlite3
import json
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from db import get_db_connection, init_db

def seed_database():
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing data to allow fresh re-seeding
    cursor.execute("DELETE FROM certificates")
    cursor.execute("DELETE FROM feedback")
    cursor.execute("DELETE FROM deliveries")
    cursor.execute("DELETE FROM ngos")
    cursor.execute("DELETE FROM donations")
    cursor.execute("DELETE FROM trust_scores")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM sqlite_sequence")

    now = datetime.now()

    # Seed Users
    users_data = [
        ('Green Harvest Kitchen', '9876543210', 'donor@foodshare.org', generate_password_hash('donor123'), 'DONOR', 1),
        ('Hope Shelter & Care', '9876543211', 'ngo@foodshare.org', generate_password_hash('ngo123'), 'NGO', 1),
        ('Alex Delivery Express', '9876543212', 'driver@foodshare.org', generate_password_hash('driver123'), 'DELIVERY', 1),
        ('System Administrator', '9876543213', 'admin@foodshare.org', generate_password_hash('admin123'), 'ADMIN', 1),
        ('City Relief Foundation', '9876543214', 'cityshelter@foodshare.org', generate_password_hash('ngo123'), 'NGO', 1),
        ('Royal Banquet Hall', '9876543215', 'royal@foodshare.org', generate_password_hash('donor123'), 'DONOR', 1),
    ]

    cursor.executemany('''
        INSERT INTO users (full_name, mobile, email, password_hash, role, is_verified)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', users_data)

    donor_id = 1
    ngo1_user_id = 2
    driver_id = 3
    admin_id = 4
    ngo2_user_id = 5
    donor2_id = 6

    # Seed NGOs details
    ngos_data = [
        (ngo1_user_id, 'Hope Shelter & Care', 120, '42 Community Lane, Indiranagar, Bengaluru', 'VERIFIED', 12.9784, 77.6408),
        (ngo2_user_id, 'City Relief Foundation', 80, '15 Peace Road, Koramangala, Bengaluru', 'VERIFIED', 12.9352, 77.6245),
    ]

    cursor.executemany('''
        INSERT INTO ngos (user_id, org_name, capacity, address, verification_status, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', ngos_data)

    # Seed Trust Scores
    trust_history_1 = json.dumps([
        {"event": "Initial Base Score", "points": "+85", "date": (now - timedelta(days=10)).strftime("%Y-%m-%d")},
        {"event": "Verified Donation: Chicken Biryani", "points": "+5", "date": (now - timedelta(days=2)).strftime("%Y-%m-%d")},
        {"event": "5-Star Receiver Feedback", "points": "+3", "date": (now - timedelta(days=2)).strftime("%Y-%m-%d")}
    ])
    
    trust_history_2 = json.dumps([
        {"event": "Initial Base Score", "points": "+85", "date": (now - timedelta(days=5)).strftime("%Y-%m-%d")}
    ])

    cursor.execute('''
        INSERT INTO trust_scores (user_id, score, history_json)
        VALUES (?, ?, ?)
    ''', (donor_id, 93, trust_history_1))

    cursor.execute('''
        INSERT INTO trust_scores (user_id, score, history_json)
        VALUES (?, ?, ?)
    ''', (donor2_id, 88, trust_history_2))

    # Food Images preset URLs
    img_biryani = "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=600&auto=format&fit=crop&q=80"
    img_rice = "https://images.unsplash.com/photo-1516714435131-44d6b64dc6a2?w=600&auto=format&fit=crop&q=80"
    img_bakery = "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=600&auto=format&fit=crop&q=80"
    img_fruits = "https://images.unsplash.com/photo-1610832958506-aa56368176cf?w=600&auto=format&fit=crop&q=80"
    img_cooked = "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&auto=format&fit=crop&q=80"
    img_veggies = "https://images.unsplash.com/photo-1540420773420-3366772f4999?w=600&auto=format&fit=crop&q=80"

    # Donations
    exp_avail_1 = (now + timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M")
    exp_avail_2 = (now + timedelta(minutes=45)).strftime("%Y-%m-%dT%H:%M") # Expiring soon
    exp_avail_3 = (now + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M")
    exp_avail_4 = (now + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M")
    exp_claimed = (now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
    exp_intransit = (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
    exp_delivered = (now - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M")

    prep_time = (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")

    donations = [
        # ID 1: Available Biryani
        (donor_id, 'Green Harvest Kitchen', 'Hyderabadi Chicken Biryani & Gravy', 'Biryani', '15 kg', 45, 
         'Freshly prepared excess biryani from corporate event. Packed safely in thermal containers.', 
         prep_time, exp_avail_1, '12 MG Road, CBD, Bengaluru', prep_time, exp_avail_1, img_biryani, 'AVAILABLE', 12.9716, 77.5946),
        
        # ID 2: Available Rice (Expiring soon)
        (donor_id, 'Green Harvest Kitchen', 'Steamed Basmati Rice & Dal Fry', 'Rice', '20 kg', 60,
         'High quality basmati rice and yellow dal, untouched surplus.',
         prep_time, exp_avail_2, '12 MG Road, CBD, Bengaluru', prep_time, exp_avail_2, img_rice, 'AVAILABLE', 12.9716, 77.5946),
        
        # ID 3: Available Bakery
        (donor2_id, 'Royal Banquet Hall', 'Fresh Artisanal Bread & Muffins', 'Bakery', '60 Items', 30,
         'Assorted whole wheat rolls, croissants and fruit muffins baked today.',
         prep_time, exp_avail_3, '88 Residency Road, Bengaluru', prep_time, exp_avail_3, img_bakery, 'AVAILABLE', 12.9650, 77.6000),

        # ID 4: Available Fruits
        (donor2_id, 'Royal Banquet Hall', 'Organic Farm Apples & Bananas', 'Fruits', '25 kg', 50,
         'Fresh crisp apples and ripe yellow bananas ready for immediate distribution.',
         prep_time, exp_avail_4, '88 Residency Road, Bengaluru', prep_time, exp_avail_4, img_fruits, 'AVAILABLE', 12.9650, 77.6000),

        # ID 5: Claimed Meal
        (donor_id, 'Green Harvest Kitchen', 'Paneer Butter Masala & Naan', 'Cooked Meals', '12 kg', 35,
         'Delicious North Indian meal packages.',
         prep_time, exp_claimed, '12 MG Road, CBD, Bengaluru', prep_time, exp_claimed, img_cooked, 'CLAIMED', 12.9716, 77.5946),

        # ID 6: In Transit Meal
        (donor_id, 'Green Harvest Kitchen', 'Mixed Vegetable Pulao & Raita', 'Cooked Meals', '18 kg', 50,
         'Nutritious vegetable pulao with cucumber raita.',
         prep_time, exp_intransit, '12 MG Road, CBD, Bengaluru', prep_time, exp_intransit, img_veggies, 'IN_TRANSIT', 12.9716, 77.5946),

        # ID 7: Verified & Completed Meal
        (donor_id, 'Green Harvest Kitchen', 'Special South Indian Meal Boxes', 'Cooked Meals', '30 Boxes', 30,
         'Complete tiffin boxes including rice, sambar, rasam and sweet.',
         prep_time, exp_delivered, '12 MG Road, CBD, Bengaluru', prep_time, exp_delivered, img_cooked, 'VERIFIED', 12.9716, 77.5946),
    ]

    cursor.executemany('''
        INSERT INTO donations (donor_id, donor_name, food_name, category, quantity, servings, description, prep_time, expiry_time, pickup_address, availability_from, availability_until, image_url, status, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', donations)

    # Deliveries
    cursor.execute('''
        INSERT INTO deliveries (donation_id, ngo_id, delivery_partner_id, status, pickup_time, delivery_time, current_lat, current_lng)
        VALUES (5, ?, NULL, 'CLAIMED', NULL, NULL, 12.9716, 77.5946)
    ''', (ngo1_user_id,))

    cursor.execute('''
        INSERT INTO deliveries (donation_id, ngo_id, delivery_partner_id, status, pickup_time, delivery_time, current_lat, current_lng)
        VALUES (6, ?, ?, 'IN_TRANSIT', ?, NULL, 12.9550, 77.6100)
    ''', (ngo1_user_id, driver_id, (now - timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")))

    cursor.execute('''
        INSERT INTO deliveries (donation_id, ngo_id, delivery_partner_id, status, pickup_time, delivery_time, current_lat, current_lng)
        VALUES (7, ?, ?, 'VERIFIED', ?, ?, 12.9784, 77.6408)
    ''', (ngo2_user_id, driver_id, (now - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")))

    # Feedback
    cursor.execute('''
        INSERT INTO feedback (donation_id, donor_id, ngo_id, rating, comments, photo_url)
        VALUES (7, ?, ?, 5, 'Food arrived warm and perfectly fresh! Distributed to 30 children in our shelter. Thank you Green Harvest Kitchen!', ?)
    ''', (donor_id, ngo2_user_id, img_cooked))

    # Certificate
    cursor.execute('''
        INSERT INTO certificates (donor_id, title, donations_count, meals_supported, issued_date, cert_code)
        VALUES (?, 'Community Hunger Champion Award', 5, 210, ?, 'FOODSHARE-CERT-2026-GH93')
    ''', (donor_id, now.strftime("%B %d, %Y")))

    conn.commit()
    conn.close()
    print("Database seeded with sample demo data successfully.")

if __name__ == '__main__':
    seed_database()
