import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            is_verified INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Donations Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id INTEGER NOT NULL,
            donor_name TEXT NOT NULL,
            food_name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity TEXT NOT NULL,
            servings INTEGER NOT NULL,
            description TEXT,
            prep_time TEXT NOT NULL,
            expiry_time TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            availability_from TEXT,
            availability_until TEXT,
            image_url TEXT,
            status TEXT DEFAULT 'AVAILABLE',
            latitude REAL DEFAULT 12.9716,
            longitude REAL DEFAULT 77.5946,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(donor_id) REFERENCES users(id)
        )
    ''')

    # NGOs Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ngos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            org_name TEXT NOT NULL,
            capacity INTEGER DEFAULT 50,
            address TEXT NOT NULL,
            verification_status TEXT DEFAULT 'VERIFIED',
            latitude REAL DEFAULT 12.9352,
            longitude REAL DEFAULT 77.6245,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    # Deliveries Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id INTEGER UNIQUE NOT NULL,
            ngo_id INTEGER NOT NULL,
            delivery_partner_id INTEGER,
            status TEXT DEFAULT 'CLAIMED',
            pickup_time TEXT,
            delivery_time TEXT,
            current_lat REAL,
            current_lng REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(donation_id) REFERENCES donations(id),
            FOREIGN KEY(ngo_id) REFERENCES users(id),
            FOREIGN KEY(delivery_partner_id) REFERENCES users(id)
        )
    ''')

    # Feedback Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id INTEGER UNIQUE NOT NULL,
            donor_id INTEGER NOT NULL,
            ngo_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comments TEXT,
            photo_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(donation_id) REFERENCES donations(id),
            FOREIGN KEY(donor_id) REFERENCES users(id),
            FOREIGN KEY(ngo_id) REFERENCES users(id)
        )
    ''')

    # Trust Scores Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trust_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            score INTEGER DEFAULT 85,
            history_json TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    # Certificates Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            donations_count INTEGER NOT NULL,
            meals_supported INTEGER NOT NULL,
            issued_date TEXT NOT NULL,
            cert_code TEXT UNIQUE NOT NULL,
            FOREIGN KEY(donor_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
