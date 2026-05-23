import sqlite3
import os
import datetime

DB_PATH = 'health_monitor.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Users Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            age INTEGER,
            quiz_completed INTEGER DEFAULT 0
        )
    ''')
    
    # Health Profiles Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS health_profiles (
            user_id INTEGER PRIMARY KEY,
            cardiac_history INTEGER,
            respiratory_history INTEGER,
            immune_history INTEGER,
            diabetes INTEGER,
            smoking INTEGER,
            exercise_freq TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    # Vital Logs Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS vital_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            heart_rate INTEGER,
            spo2 INTEGER,
            temperature REAL,
            bp INTEGER,
            health_score INTEGER,
            prediction_text TEXT,
            condition_label TEXT,
            logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def create_user(username, password_hash, full_name, age):
    try:
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO users (username, password_hash, full_name, age) VALUES (?, ?, ?, ?)',
            (username, password_hash, full_name, age)
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def get_user_by_username(username):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user

def save_health_profile(user_id, cardiac, respiratory, immune, diabetes, smoking, exercise):
    conn = get_db_connection()
    conn.execute('''
        INSERT OR REPLACE INTO health_profiles (user_id, cardiac_history, respiratory_history, immune_history, diabetes, smoking, exercise_freq)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, cardiac, respiratory, immune, diabetes, smoking, exercise))
    conn.execute('UPDATE users SET quiz_completed = 1 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

def get_health_profile(user_id):
    conn = get_db_connection()
    profile = conn.execute('SELECT * FROM health_profiles WHERE user_id = ?', (user_id,)).fetchone()
    conn.close()
    return profile

def log_vitals(user_id, hr, spo2, temp, bp, score, p_text, p_cond):
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO vital_logs (user_id, heart_rate, spo2, temperature, bp, health_score, prediction_text, condition_label)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, hr, spo2, temp, bp, score, p_text, p_cond))
    conn.commit()
    conn.close()

def get_recent_vitals(user_id, limit=30):
    conn = get_db_connection()
    logs = conn.execute('''
        SELECT * FROM vital_logs WHERE user_id = ? ORDER BY logged_at DESC LIMIT ?
    ''', (user_id, limit)).fetchall()
    conn.close()
    return logs

def get_vital_averages(user_id):
    conn = get_db_connection()
    row = conn.execute('''
        SELECT 
            AVG(heart_rate) as avg_hr, 
            AVG(spo2) as avg_spo2, 
            AVG(temperature) as avg_temp, 
            AVG(bp) as avg_bp
        FROM vital_logs WHERE user_id = ?
    ''', (user_id,)).fetchone()
    conn.close()
    return row
