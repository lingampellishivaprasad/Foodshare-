import os
import json
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection, init_db
from seed import seed_database

app = Flask(__name__)
app.secret_key = 'foodshare_super_secret_hackathon_key_2026'

# Ensure database exists and is seeded on startup if not existing
db_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')
if not os.path.exists(db_file):
    init_db()
    seed_database()

# Helper: Helper for formatting dates and times
@app.template_filter('datetimeformat')
def datetimeformat(value, format='%b %d, %Y %I:%M %p'):
    if not value:
        return ''
    try:
        dt = datetime.strptime(value, '%Y-%m-%dT%H:%M')
        return dt.strftime(format)
    except Exception:
        return value

# Helper: Trust score recalculator
def recalculate_donor_trust(donor_id, points_change, reason):
    conn = get_db_connection()
    cursor = conn.cursor()
    row = cursor.execute('SELECT score, history_json FROM trust_scores WHERE user_id = ?', (donor_id,)).fetchone()
    
    current_score = 85
    history = []
    if row:
        current_score = row['score']
        if row['history_json']:
            try:
                history = json.loads(row['history_json'])
            except Exception:
                history = []
    
    new_score = max(0, min(100, current_score + points_change))
    new_entry = {
        "event": reason,
        "points": f"+{points_change}" if points_change >= 0 else f"{points_change}",
        "date": datetime.now().strftime("%Y-%m-%d")
    }
    history.insert(0, new_entry)
    
    if row:
        cursor.execute('''
            UPDATE trust_scores SET score = ?, history_json = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?
        ''', (new_score, json.dumps(history), donor_id))
    else:
        cursor.execute('''
            INSERT INTO trust_scores (user_id, score, history_json) VALUES (?, ?, ?)
        ''', (donor_id, new_score, json.dumps(history)))
    
    conn.commit()
    conn.close()
    return new_score

# Helper: Auto-check and mark expired donations
def update_expired_donations():
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%dT%H:%M")
    cursor.execute('''
        UPDATE donations 
        SET status = 'EXPIRED' 
        WHERE status = 'AVAILABLE' AND expiry_time <= ?
    ''', (now_str,))
    conn.commit()
    conn.close()

# --- ROUTES ---

@app.route('/')
def index():
    update_expired_donations()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    total_rescued = cursor.execute("SELECT COUNT(*) FROM donations WHERE status IN ('DELIVERED', 'VERIFIED')").fetchone()[0]
    total_donations = cursor.execute("SELECT COUNT(*) FROM donations").fetchone()[0]
    meals_supported = cursor.execute("SELECT COALESCE(SUM(servings), 0) FROM donations WHERE status IN ('DELIVERED', 'VERIFIED')").fetchone()[0]
    active_ngos = cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'NGO' AND is_verified = 1").fetchone()[0]
    
    recent_donations = cursor.execute('''
        SELECT * FROM donations 
        WHERE status = 'AVAILABLE' 
        ORDER BY created_at DESC LIMIT 6
    ''').fetchall()
    
    conn.close()
    return render_template('index.html', 
                           total_rescued=total_rescued, 
                           total_donations=total_donations,
                           meals_supported=meals_supported, 
                           active_ngos=active_ngos,
                           recent_donations=recent_donations)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['email'] = user['email']
            session['role'] = user['role']
            session['mobile'] = user['mobile']
            
            flash('Logged in successfully!', 'success')
            
            # Redirect by Role
            if user['role'] == 'DONOR':
                return redirect(url_for('donor_dashboard'))
            elif user['role'] == 'NGO':
                return redirect(url_for('ngo_dashboard'))
            elif user['role'] == 'DELIVERY':
                return redirect(url_for('delivery_dashboard'))
            elif user['role'] == 'ADMIN':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('index'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')
            return render_template('login.html', email=email)
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        mobile = request.form.get('mobile', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        role = request.form.get('role', 'DONOR')
        otp = request.form.get('otp', '').strip()
        
        if not full_name or not mobile or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
            
        # Simulated OTP check (Accept 123456 or any entered 6-digit OTP for test mode)
        if otp and len(otp) != 6:
            flash('Invalid simulated OTP. Please use code 123456 for testing.', 'danger')
            return render_template('register.html')
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        existing = cursor.execute('SELECT * FROM users WHERE email = ? OR mobile = ?', (email, mobile)).fetchone()
        if existing:
            conn.close()
            flash('Email or Mobile number is already registered.', 'warning')
            return render_template('register.html')
            
        pwd_hash = generate_password_hash(password)
        cursor.execute('''
            INSERT INTO users (full_name, mobile, email, password_hash, role, is_verified)
            VALUES (?, ?, ?, ?, ?, 1)
        ''', (full_name, mobile, email, pwd_hash, role))
        
        new_user_id = cursor.lastrowid
        
        # If registered as NGO, add NGO record
        if role == 'NGO':
            cursor.execute('''
                INSERT INTO ngos (user_id, org_name, capacity, address, verification_status)
                VALUES (?, ?, 50, 'Registered Address', 'VERIFIED')
            ''', (new_user_id, full_name))
            
        # Initialize Trust Score if Donor
        if role == 'DONOR':
            initial_history = json.dumps([
                {"event": "Account Registration & Verification", "points": "+85", "date": datetime.now().strftime("%Y-%m-%d")}
            ])
            cursor.execute('''
                INSERT INTO trust_scores (user_id, score, history_json)
                VALUES (?, 85, ?)
            ''', (new_user_id, initial_history))
            
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please log in with your credentials.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/donor')
def donor_dashboard():
    if session.get('role') != 'DONOR':
        flash('Access restricted to Donors.', 'warning')
        return redirect(url_for('login'))
        
    donor_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    donations = cursor.execute('SELECT * FROM donations WHERE donor_id = ? ORDER BY created_at DESC', (donor_id,)).fetchall()
    
    total_donations = len(donations)
    successful_donations = sum(1 for d in donations if d['status'] in ('DELIVERED', 'VERIFIED'))
    meals_supported = sum(d['servings'] for d in donations if d['status'] in ('DELIVERED', 'VERIFIED'))
    
    trust_row = cursor.execute('SELECT score, history_json FROM trust_scores WHERE user_id = ?', (donor_id,)).fetchone()
    trust_score = trust_row['score'] if trust_row else 85
    trust_history = json.loads(trust_row['history_json']) if trust_row and trust_row['history_json'] else []
    
    certificates = cursor.execute('SELECT * FROM certificates WHERE donor_id = ? ORDER BY id DESC', (donor_id,)).fetchall()
    
    conn.close()
    return render_template('donor.html',
                           donations=donations,
                           total_donations=total_donations,
                           successful_donations=successful_donations,
                           meals_supported=meals_supported,
                           trust_score=trust_score,
                           trust_history=trust_history,
                           certificates=certificates)

@app.route('/ngo')
def ngo_dashboard():
    if session.get('role') != 'NGO':
        flash('Access restricted to NGOs / Shelters.', 'warning')
        return redirect(url_for('login'))
        
    update_expired_donations()
    ngo_user_id = session.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    ngo_info = cursor.execute('SELECT * FROM ngos WHERE user_id = ?', (ngo_user_id,)).fetchone()
    
    # Available Food
    available_donations = cursor.execute('''
        SELECT d.*, ts.score as donor_trust 
        FROM donations d 
        LEFT JOIN trust_scores ts ON d.donor_id = ts.user_id 
        WHERE d.status = 'AVAILABLE' 
        ORDER BY d.expiry_time ASC
    ''').fetchall()
    
    # Claimed by this NGO
    claimed_donations = cursor.execute('''
        SELECT d.*, del.status as delivery_status, del.id as delivery_id, del.delivery_partner_id, u.full_name as driver_name, u.mobile as driver_phone
        FROM donations d
        JOIN deliveries del ON d.id = del.donation_id
        LEFT JOIN users u ON del.delivery_partner_id = u.id
        WHERE del.ngo_id = ? AND d.status NOT IN ('VERIFIED')
        ORDER BY del.updated_at DESC
    ''', (ngo_user_id,)).fetchall()
    
    # Completed / Verified
    completed_donations = cursor.execute('''
        SELECT d.*, f.rating, f.comments, f.created_at as verified_at
        FROM donations d
        JOIN deliveries del ON d.id = del.donation_id
        LEFT JOIN feedback f ON d.id = f.donation_id
        WHERE del.ngo_id = ? AND d.status = 'VERIFIED'
        ORDER BY d.created_at DESC
    ''', (ngo_user_id,)).fetchall()
    
    # Simple Rule-based Recommended Score calculation
    # Highest score = Expiring soonest + High donor trust + High servings
    recommended = []
    now = datetime.now()
    for item in available_donations:
        score = 0
        try:
            exp = datetime.strptime(item['expiry_time'], '%Y-%m-%dT%H:%M')
            hours_left = max(0.1, (exp - now).total_seconds() / 3600.0)
            score += max(0, (12 - hours_left) * 5) # Closer to expiry -> higher priority
        except Exception:
            hours_left = 4
            
        score += (item['donor_trust'] or 85) * 0.4
        score += min(50, item['servings'])
        
        reason = []
        if hours_left < 2:
            reason.append("Urgent: Expiring within 2 hours")
        if (item['donor_trust'] or 85) >= 90:
            reason.append("High Trust Donor (90+)")
        if item['servings'] >= 40:
            reason.append(f"High capacity ({item['servings']} servings)")
        if not reason:
            reason.append("Fresh listing matching shelter needs")
            
        rec_item = dict(item)
        rec_item['smart_score'] = int(score)
        rec_item['match_reason'] = " • ".join(reason)
        rec_item['hours_left'] = round(hours_left, 1)
        recommended.append(rec_item)
        
    recommended.sort(key=lambda x: x['smart_score'], reverse=True)
    
    conn.close()
    return render_template('ngo.html',
                           ngo_info=ngo_info,
                           available_donations=available_donations,
                           claimed_donations=claimed_donations,
                           completed_donations=completed_donations,
                           recommended=recommended[:3])

@app.route('/delivery')
def delivery_dashboard():
    if session.get('role') != 'DELIVERY':
        flash('Access restricted to Delivery Partners.', 'warning')
        return redirect(url_for('login'))
        
    driver_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Available pickups waiting for assignment
    available_pickups = cursor.execute('''
        SELECT d.*, del.id as delivery_id, n.org_name as ngo_name, n.address as ngo_address
        FROM donations d
        JOIN deliveries del ON d.id = del.donation_id
        JOIN users n ON del.ngo_id = n.id
        WHERE del.delivery_partner_id IS NULL AND d.status = 'CLAIMED'
        ORDER BY d.created_at DESC
    ''').fetchall()
    
    # Active deliveries assigned to this driver
    active_deliveries = cursor.execute('''
        SELECT d.*, del.id as delivery_id, del.status as delivery_status, n.full_name as ngo_name, n.mobile as ngo_phone
        FROM donations d
        JOIN deliveries del ON d.id = del.donation_id
        JOIN users n ON del.ngo_id = n.id
        WHERE del.delivery_partner_id = ? AND d.status IN ('ASSIGNED', 'PICKED_UP', 'IN_TRANSIT', 'NEAR_DESTINATION')
        ORDER BY del.updated_at DESC
    ''', (driver_id,)).fetchall()
    
    # Completed deliveries history
    completed_deliveries = cursor.execute('''
        SELECT d.*, del.id as delivery_id, del.delivery_time, n.full_name as ngo_name
        FROM donations d
        JOIN deliveries del ON d.id = del.donation_id
        JOIN users n ON del.ngo_id = n.id
        WHERE del.delivery_partner_id = ? AND d.status IN ('DELIVERED', 'VERIFIED')
        ORDER BY del.delivery_time DESC
    ''', (driver_id,)).fetchall()
    
    conn.close()
    return render_template('delivery.html',
                           available_pickups=available_pickups,
                           active_deliveries=active_deliveries,
                           completed_deliveries=completed_deliveries)

@app.route('/tracking/<int:delivery_id>')
def tracking(delivery_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    delivery = cursor.execute('''
        SELECT del.*, d.food_name, d.category, d.quantity, d.servings, d.pickup_address, d.donor_name, d.status as donation_status,
               driver.full_name as driver_name, driver.mobile as driver_phone,
               ngo.full_name as ngo_name, ngo.mobile as ngo_phone
        FROM deliveries del
        JOIN donations d ON del.donation_id = d.id
        LEFT JOIN users driver ON del.delivery_partner_id = driver.id
        JOIN users ngo ON del.ngo_id = ngo.id
        WHERE del.id = ?
    ''', (delivery_id,)).fetchone()
    
    conn.close()
    if not delivery:
        flash('Delivery tracking record not found.', 'danger')
        return redirect(url_for('index'))
        
    return render_template('tracking.html', delivery=delivery)

@app.route('/impact')
def impact():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    total_rescued_count = cursor.execute("SELECT COUNT(*) FROM donations WHERE status IN ('DELIVERED', 'VERIFIED')").fetchone()[0]
    total_donations_count = cursor.execute("SELECT COUNT(*) FROM donations").fetchone()[0]
    total_servings = cursor.execute("SELECT COALESCE(SUM(servings), 0) FROM donations WHERE status IN ('DELIVERED', 'VERIFIED')").fetchone()[0]
    verified_ngos_count = cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'NGO' AND is_verified = 1").fetchone()[0]
    active_drivers_count = cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'DELIVERY'").fetchone()[0]
    
    # Approx 0.4 kg per serving, CO2 savings = 2.5 kg per kg food saved
    est_kg_rescued = round(total_servings * 0.4, 1)
    co2_saved_kg = round(est_kg_rescued * 2.5, 1)
    
    categories_breakdown = cursor.execute('''
        SELECT category, COUNT(*) as count, SUM(servings) as total_servings 
        FROM donations 
        GROUP BY category
    ''').fetchall()
    
    recent_activity = cursor.execute('''
        SELECT d.food_name, d.servings, d.donor_name, d.status, d.created_at 
        FROM donations d 
        ORDER BY d.created_at DESC LIMIT 8
    ''').fetchall()
    
    conn.close()
    return render_template('impact.html',
                           total_rescued_count=total_rescued_count,
                           total_donations_count=total_donations_count,
                           total_servings=total_servings,
                           verified_ngos_count=verified_ngos_count,
                           active_drivers_count=active_drivers_count,
                           est_kg_rescued=est_kg_rescued,
                           co2_saved_kg=co2_saved_kg,
                           categories_breakdown=categories_breakdown,
                           recent_activity=recent_activity)

@app.route('/certificate/<int:cert_id>')
def certificate_view(cert_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cert = cursor.execute('''
        SELECT c.*, u.full_name as donor_name, u.email as donor_email
        FROM certificates c
        JOIN users u ON c.donor_id = u.id
        WHERE c.id = ?
    ''', (cert_id,)).fetchone()
    
    conn.close()
    if not cert:
        flash('Certificate record not found.', 'danger')
        return redirect(url_for('donor_dashboard'))
        
    return render_template('certificate.html', cert=cert)

@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'ADMIN':
        flash('Admin access required.', 'warning')
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    users = cursor.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    ngos = cursor.execute('''
        SELECT n.*, u.email, u.mobile 
        FROM ngos n 
        JOIN users u ON n.user_id = u.id
    ''').fetchall()
    donations = cursor.execute('SELECT * FROM donations ORDER BY created_at DESC').fetchall()
    deliveries = cursor.execute('''
        SELECT del.*, d.food_name, driver.full_name as driver_name, ngo.full_name as ngo_name
        FROM deliveries del
        JOIN donations d ON del.donation_id = d.id
        LEFT JOIN users driver ON del.delivery_partner_id = driver.id
        JOIN users ngo ON del.ngo_id = ngo.id
        ORDER BY del.updated_at DESC
    ''').fetchall()
    
    conn.close()
    return render_template('admin.html', users=users, ngos=ngos, donations=donations, deliveries=deliveries)

# --- API ENDPOINTS FOR AJAX ---

@app.route('/api/donations', methods=['POST'])
def api_create_donation():
    if session.get('role') != 'DONOR':
        return jsonify({'success': False, 'message': 'Unauthorized. Please login as Donor.'}), 403
        
    food_name = request.form.get('food_name', '').strip()
    category = request.form.get('category', 'Cooked Meals')
    quantity = request.form.get('quantity', '').strip()
    servings = int(request.form.get('servings', 1))
    description = request.form.get('description', '').strip()
    prep_time = request.form.get('prep_time', '').strip()
    spoilage_hours = int(request.form.get('spoilage_hours', 4))
    pickup_address = request.form.get('pickup_address', '').strip()
    image_url = request.form.get('image_url', '').strip()
    
    if not food_name or not quantity or not pickup_address:
        return jsonify({'success': False, 'message': 'Please complete all required fields.'}), 400
        
    # Calculate expiry timestamp
    now = datetime.now()
    if not prep_time:
        prep_time = now.strftime("%Y-%m-%dT%H:%M")
        
    try:
        prep_dt = datetime.strptime(prep_time, "%Y-%m-%dT%H:%M")
    except Exception:
        prep_dt = now
        
    expiry_dt = prep_dt + timedelta(hours=spoilage_hours)
    expiry_time = expiry_dt.strftime("%Y-%m-%dT%H:%M")
    
    # Image fallback mapping if not provided
    if not image_url:
        images_map = {
            'Biryani': 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=600&auto=format&fit=crop&q=80',
            'Rice': 'https://images.unsplash.com/photo-1516714435131-44d6b64dc6a2?w=600&auto=format&fit=crop&q=80',
            'Bakery': 'https://images.unsplash.com/photo-1509440159596-0249088772ff?w=600&auto=format&fit=crop&q=80',
            'Fruits': 'https://images.unsplash.com/photo-1610832958506-aa56368176cf?w=600&auto=format&fit=crop&q=80',
            'Vegetables': 'https://images.unsplash.com/photo-1540420773420-3366772f4999?w=600&auto=format&fit=crop&q=80',
            'Packaged Food': 'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=600&auto=format&fit=crop&q=80',
            'Cooked Meals': 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&auto=format&fit=crop&q=80',
        }
        image_url = images_map.get(category, images_map['Cooked Meals'])
        
    donor_id = session.get('user_id')
    donor_name = session.get('full_name')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO donations 
        (donor_id, donor_name, food_name, category, quantity, servings, description, prep_time, expiry_time, pickup_address, availability_from, availability_until, image_url, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'AVAILABLE')
    ''', (donor_id, donor_name, food_name, category, quantity, servings, description, prep_time, expiry_time, pickup_address, prep_time, expiry_time, image_url))
    
    conn.commit()
    conn.close()
    
    # Increase donor trust score by +2 for creating a donation
    recalculate_donor_trust(donor_id, 2, f"Created new food listing: {food_name}")
    
    return jsonify({'success': True, 'message': 'Food donation created successfully!'})

@app.route('/api/claim', methods=['POST'])
def api_claim_food():
    if session.get('role') != 'NGO':
        return jsonify({'success': False, 'message': 'Only NGOs can claim food.'}), 403
        
    donation_id = request.form.get('donation_id')
    ngo_user_id = session.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    donation = cursor.execute('SELECT * FROM donations WHERE id = ?', (donation_id,)).fetchone()
    if not donation or donation['status'] != 'AVAILABLE':
        conn.close()
        return jsonify({'success': False, 'message': 'This donation is no longer available.'}), 400
        
    # Check expiry
    now_str = datetime.now().strftime("%Y-%m-%dT%H:%M")
    if donation['expiry_time'] <= now_str:
        cursor.execute("UPDATE donations SET status = 'EXPIRED' WHERE id = ?", (donation_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': False, 'message': 'This food donation has expired and cannot be claimed.'}), 400
        
    # Update donation status
    cursor.execute("UPDATE donations SET status = 'CLAIMED' WHERE id = ?", (donation_id,))
    
    # Create delivery entry
    cursor.execute('''
        INSERT INTO deliveries (donation_id, ngo_id, status)
        VALUES (?, ?, 'CLAIMED')
    ''', (donation_id, ngo_user_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Donation claimed successfully! Assigned for pickup.'})

@app.route('/api/delivery/status', methods=['POST'])
def api_update_delivery_status():
    if session.get('role') != 'DELIVERY':
        return jsonify({'success': False, 'message': 'Only delivery partners can update status.'}), 403
        
    delivery_id = request.form.get('delivery_id')
    new_status = request.form.get('status')
    driver_id = session.get('user_id')
    
    valid_statuses = ['ASSIGNED', 'PICKED_UP', 'IN_TRANSIT', 'NEAR_DESTINATION', 'DELIVERED']
    if new_status not in valid_statuses:
        return jsonify({'success': False, 'message': 'Invalid delivery status.'}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    delivery = cursor.execute('SELECT * FROM deliveries WHERE id = ?', (delivery_id,)).fetchone()
    if not delivery:
        conn.close()
        return jsonify({'success': False, 'message': 'Delivery record not found.'}), 404
        
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if new_status == 'ASSIGNED':
        cursor.execute('''
            UPDATE deliveries SET delivery_partner_id = ?, status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (driver_id, new_status, delivery_id))
    elif new_status == 'PICKED_UP':
        cursor.execute('''
            UPDATE deliveries SET status = ?, pickup_time = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (new_status, now_str, delivery_id))
    elif new_status == 'DELIVERED':
        cursor.execute('''
            UPDATE deliveries SET status = ?, delivery_time = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (new_status, now_str, delivery_id))
    else:
        cursor.execute('''
            UPDATE deliveries SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        ''', (new_status, delivery_id))
        
    # Sync status in donations table
    cursor.execute('UPDATE donations SET status = ? WHERE id = ?', (new_status, delivery['donation_id']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Delivery status updated to {new_status}.'})

@app.route('/api/verify', methods=['POST'])
def api_verify_receipt():
    if session.get('role') != 'NGO':
        return jsonify({'success': False, 'message': 'Only NGOs can verify food receipt.'}), 403
        
    donation_id = request.form.get('donation_id')
    rating = int(request.form.get('rating', 5))
    comments = request.form.get('comments', '').strip()
    photo_url = request.form.get('photo_url', '').strip()
    
    ngo_user_id = session.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    donation = cursor.execute('SELECT * FROM donations WHERE id = ?', (donation_id,)).fetchone()
    if not donation:
        conn.close()
        return jsonify({'success': False, 'message': 'Donation not found.'}), 404
        
    # Mark donation as VERIFIED
    cursor.execute("UPDATE donations SET status = 'VERIFIED' WHERE id = ?", (donation_id,))
    cursor.execute("UPDATE deliveries SET status = 'VERIFIED', updated_at = CURRENT_TIMESTAMP WHERE donation_id = ?", (donation_id,))
    
    # Save feedback
    cursor.execute('''
        INSERT INTO feedback (donation_id, donor_id, ngo_id, rating, comments, photo_url)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (donation_id, donation['donor_id'], ngo_user_id, rating, comments, photo_url))
    
    conn.commit()
    
    # Update Donor Trust Score (+5 for 5-star, +3 for 4-star, +1 otherwise)
    points = 5 if rating == 5 else (3 if rating >= 4 else 1)
    recalculate_donor_trust(donation['donor_id'], points, f"Verified delivery ({rating} stars): {donation['food_name']}")
    
    # Check for Certificate Eligibility (Generate certificate if donor has >= 3 verified donations)
    verified_count = cursor.execute('''
        SELECT COUNT(*) FROM donations WHERE donor_id = ? AND status = 'VERIFIED'
    ''', (donation['donor_id'],)).fetchone()[0]
    
    meals_count = cursor.execute('''
        SELECT COALESCE(SUM(servings), 0) FROM donations WHERE donor_id = ? AND status = 'VERIFIED'
    ''', (donation['donor_id'],)).fetchone()[0]
    
    if verified_count >= 3:
        existing_cert = cursor.execute('SELECT * FROM certificates WHERE donor_id = ?', (donation['donor_id'],)).fetchone()
        if not existing_cert:
            cert_code = f"FOODSHARE-CERT-{datetime.now().strftime('%Y')}-DONOR{donation['donor_id']}"
            cursor.execute('''
                INSERT INTO certificates (donor_id, title, donations_count, meals_supported, issued_date, cert_code)
                VALUES (?, 'Verified Food Impact Champion', ?, ?, ?, ?)
            ''', (donation['donor_id'], verified_count, meals_count, datetime.now().strftime("%B %d, %Y"), cert_code))
            conn.commit()
            
    conn.close()
    return jsonify({'success': True, 'message': 'Receipt verified! Donor trust score updated.'})

@app.route('/api/admin/ngo/verify', methods=['POST'])
def api_admin_verify_ngo():
    if session.get('role') != 'ADMIN':
        return jsonify({'success': False, 'message': 'Admin access required.'}), 403
        
    ngo_id = request.form.get('ngo_id')
    status = request.form.get('status', 'VERIFIED')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE ngos SET verification_status = ? WHERE id = ?', (status, ngo_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'NGO status set to {status}.'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
