"""
app.py - Antigravity Health Monitor
Main Flask server with auth, health quiz, dashboard, and real-time monitoring.
"""
import os
import sys
import random
import hashlib
import secrets
from datetime import datetime
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, jsonify, flash)

# ---------------------------------------------------------------------------
# Ensure project root is on the path so predict / preprocess imports work
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import joblib
import pandas as pd
import numpy as np

try:
    from notifications import make_emergency_call
except Exception as e:
    print(f"Warning: Twilio notifications disabled ({e})")
    
    def make_emergency_call(label, data):
        print(f"Simulating Emergency Call: {label} - {data}")

from database import (init_db, create_user, get_user_by_username,
                      get_user_by_id, save_health_profile,
                      get_health_profile, log_vitals,
                      get_recent_vitals, get_vital_averages)

# ---------------------------------------------------------------------------
# Load ML artefacts once at startup
# ---------------------------------------------------------------------------
MODEL_PATH = os.path.join(PROJECT_ROOT, 'models', 'health_model.pkl')
PREPROCESSOR_PATH = os.path.join(PROJECT_ROOT, 'models', 'preprocessor.pkl')

model = joblib.load(MODEL_PATH)
preprocessor = joblib.load(PREPROCESSOR_PATH)

# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# Initialise database
init_db()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def predict_issue(heart_rate, spo2, temp, age, bp,
                  cardiac_history=False,
                  respiratory_history=False,
                  immune_history=False):
    """
    Re-implementation of the user's predict.py logic so we don't load .pkl
    files a second time at module level.
    """
    new_data = pd.DataFrame(
        [[heart_rate, spo2, temp, age, bp]],
        columns=['heart_rate', 'spo2', 'temperature', 'age', 'bp']
    )
    scaled_data = preprocessor.prepare_data(new_data, training=False)

    probs = model.predict_proba(scaled_data)[0]
    classes = preprocessor.encoder.classes_
    prob_map = dict(zip(classes, probs))

    if cardiac_history:
        if prob_map.get('cardiac_issue', 0) > 0.35:
            return (f"ALERT: High Cardiac Risk Detected "
                    f"({prob_map['cardiac_issue']*100:.1f}%)"), prob_map
        if prob_map.get('hypertension', 0) > 0.40:
            return "WARNING: History-based Hypertension Alert", prob_map

    if respiratory_history:
        if prob_map.get('respiratory_issue', 0) > 0.30 or spo2 < 95:
            return ("ALERT: Respiratory Instability detected "
                    "for History Patient"), prob_map

    if immune_history:
        if prob_map.get('infection', 0) > 0.35 or temp > 37.8:
            return ("ALERT: Possible Infection "
                    "(Increased Sensitivity for Immune History)"), prob_map

    standard = preprocessor.encoder.inverse_transform(
        [model.predict(scaled_data)[0]]
    )[0]
    return (f"Status: {standard} "
            f"(Confidence: {max(probs)*100:.1f}%)"), prob_map


def compute_health_score(prob_map):
    """Compute a 0-100 health score from probability map."""
    normal_prob = prob_map.get('normal', 0)
    stress_prob = prob_map.get('stress', 0)
    safe_prob = normal_prob + stress_prob * 0.5
    score = min(100, max(0, int(safe_prob * 100 + random.uniform(-3, 3))))
    return score


def derive_condition_label(prob_map):
    """Return a human-readable condition label."""
    top_class = max(prob_map, key=prob_map.get)
    label_map = {
        'normal': 'Normal',
        'stress': 'Elevated Stress',
        'cardiac_issue': 'High Cardiac Risk',
        'hypertension': 'Hypertension Risk',
        'respiratory_issue': 'Respiratory Concern',
        'critical_respiratory': 'Critical Respiratory',
        'infection': 'Infection Risk',
        'hypothermia': 'Hypothermia Risk',
        'shock': 'Shock Warning',
    }
    return label_map.get(top_class, top_class.replace('_', ' ').title())


# Global dictionary to track vitals state for each user
USER_VITALS_STATE = {}

# Emergency call cooldown tracker: { user_id: last_call_timestamp }
EMERGENCY_COOLDOWN = {}
COOLDOWN_SECONDS = 60  # Minimum gap between emergency calls per user


def check_and_trigger_emergency(user_id, hr, spo2, temp, bp, condition):
    """
    Check if vitals are dangerously out of range and trigger a Twilio call.
    Uses raw vital thresholds + ML condition label.
    Enforces a cooldown so the user isn't spammed with calls.
    """
    alerts = []

    # ── Raw vital threshold checks ──
    if hr > 130:
        alerts.append(f"Dangerously High Heart Rate: {hr} bpm")
    elif hr < 50:
        alerts.append(f"Dangerously Low Heart Rate: {hr} bpm")

    if spo2 < 90:
        alerts.append(f"Critical SpO2 Drop: {spo2}%")
    elif spo2 < 93:
        alerts.append(f"Low Oxygen Saturation: {spo2}%")

    if temp > 39.0:
        alerts.append(f"High Fever Detected: {temp}°C")
    elif temp < 35.0:
        alerts.append(f"Hypothermia Warning: {temp}°C")

    if bp > 180:
        alerts.append(f"Hypertensive Crisis: {bp} mmHg")
    elif bp < 70:
        alerts.append(f"Dangerously Low BP: {bp} mmHg")

    # ── ML model condition check (backup) ──
    critical_conditions = [
        'High Cardiac Risk', 'Critical Respiratory',
        'Shock Warning', 'Hypothermia Risk'
    ]
    if condition in critical_conditions and not alerts:
        alerts.append(f"ML Alert: {condition}")

    # ── If no alerts, nothing to do ──
    if not alerts:
        return False

    # ── Cooldown check: don't call more than once per COOLDOWN_SECONDS ──
    now = datetime.now()
    last_call = EMERGENCY_COOLDOWN.get(user_id)
    if last_call and (now - last_call).total_seconds() < COOLDOWN_SECONDS:
        print(f"⏳ Emergency cooldown active for user {user_id}. "
              f"Skipping call. ({(now - last_call).seconds}s since last)")
        return False

    # ── Fire the call ──
    alert_label = " | ".join(alerts)
    EMERGENCY_COOLDOWN[user_id] = now
    try:
        make_emergency_call(alert_label, {'hr': hr, 'spo2': spo2})
        print(f"🚨 EMERGENCY CALL TRIGGERED for user {user_id}: {alert_label}")
    except Exception as e:
        print(f"🚨 Emergency call error: {e}")

    return True

def simulate_vitals(user_id, age=45):
    """Generate realistic simulated vitals using a random walk approach."""
    # Initialize basic resting state if not exists
    if user_id not in USER_VITALS_STATE:
        USER_VITALS_STATE[user_id] = {
            'heart_rate': random.randint(70, 80),
            'spo2': random.randint(97, 99),
            'temperature': random.uniform(36.4, 36.8),
            'bp': random.randint(110, 120)
        }
        
    state = USER_VITALS_STATE[user_id]
    
    # Heart Rate: 60 - 100 bpm, fluctuation +/- 2
    hr_delta = random.uniform(-2, 2)
    state['heart_rate'] = max(60, min(100, state['heart_rate'] + hr_delta))
    
    # SpO2: 95 - 100%, fluctuation +/- 1 (stable)
    spo2_delta = random.choice([-1, 0, 1])
    state['spo2'] = max(95, min(100, state['spo2'] + spo2_delta))
    
    # Temperature: 36.1 - 37.2, fluctuation +/- 0.05
    temp_delta = random.uniform(-0.05, 0.05)
    state['temperature'] = max(36.1, min(37.2, state['temperature'] + temp_delta))
    
    # Blood Pressure: 100 - 130, fluctuation +/- 3. Correlated with HR jump.
    base_bp_delta = random.uniform(-3, 3)
    hr_impact = hr_delta * 0.5  # slight correlation between HR and BP direction
    state['bp'] = max(100, min(130, state['bp'] + base_bp_delta + hr_impact))
    
    return int(state['heart_rate']), int(state['spo2']), round(state['temperature'], 2), age, int(state['bp'])


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()
        age = request.form.get('age', 30, type=int)

        if not username or not password or not full_name:
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if len(password) < 4:
            flash('Password must be at least 4 characters.', 'error')
            return render_template('register.html')

        pw_hash = hash_password(password)
        if create_user(username, pw_hash, full_name, age):
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username already taken.', 'error')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = get_user_by_username(username)
        if user and user['password_hash'] == hash_password(password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']

            if not user['quiz_completed']:
                return redirect(url_for('health_quiz'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---------------------------------------------------------------------------
# Health quiz
# ---------------------------------------------------------------------------
@app.route('/quiz', methods=['GET', 'POST'])
@login_required
def health_quiz():
    if request.method == 'POST':
        cardiac = 1 if request.form.get('cardiac') == 'yes' else 0
        respiratory = 1 if request.form.get('respiratory') == 'yes' else 0
        immune = 1 if request.form.get('immune') == 'yes' else 0
        diabetes = 1 if request.form.get('diabetes') == 'yes' else 0
        smoking = 1 if request.form.get('smoking') == 'yes' else 0
        exercise = request.form.get('exercise', 'sedentary')

        save_health_profile(
            session['user_id'],
            cardiac, respiratory, immune, diabetes, smoking, exercise
        )
        flash('Health profile saved!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('quiz.html')


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    user = get_user_by_id(session['user_id'])
    if not user['quiz_completed']:
        return redirect(url_for('health_quiz'))

    profile = get_health_profile(session['user_id'])
    averages = get_vital_averages(session['user_id'])
    recent = get_recent_vitals(session['user_id'], limit=30)

    return render_template(
        'dashboard.html',
        user=user,
        profile=profile,
        averages=averages,
        recent_vitals=[dict(r) for r in recent] if recent else [],
    )


# ---------------------------------------------------------------------------
# API: simulate new vitals
# ---------------------------------------------------------------------------
@app.route('/api/vitals', methods=['GET'])
@login_required
def api_vitals():
    user = get_user_by_id(session['user_id'])
    profile = get_health_profile(session['user_id'])

    age = user['age'] or 45
    hr, spo2, temp, age_val, bp = simulate_vitals(session['user_id'], age)

    cardiac_flag = bool(profile['cardiac_history']) if profile else False
    resp_flag = bool(profile['respiratory_history']) if profile else False
    immune_flag = bool(profile['immune_history']) if profile else False

    prediction_text, prob_map = predict_issue(
        hr, spo2, temp, age_val, bp,
        cardiac_history=cardiac_flag,
        respiratory_history=resp_flag,
        immune_history=immune_flag,
    )

    health_score = compute_health_score(prob_map)
    condition = derive_condition_label(prob_map)

    # 🚨 Emergency Notification Check (vital thresholds + ML condition)
    check_and_trigger_emergency(session['user_id'], hr, spo2, temp, bp, condition)

    # Log to database
    log_vitals(session['user_id'], hr, spo2, temp, bp,
               health_score, prediction_text, condition)

    # Get averages for comparison
    averages = get_vital_averages(session['user_id'])

    avg_hr = averages['avg_hr'] if averages and averages['avg_hr'] else hr
    avg_spo2 = averages['avg_spo2'] if averages and averages['avg_spo2'] else spo2
    avg_temp = averages['avg_temp'] if averages and averages['avg_temp'] else temp
    avg_bp = averages['avg_bp'] if averages and averages['avg_bp'] else bp

    return jsonify({
        'heart_rate': hr,
        'spo2': spo2,
        'temperature': temp,
        'bp': bp,
        'health_score': health_score,
        'prediction': prediction_text,
        'condition': condition,
        'prob_map': {k: round(float(v) * 100, 1) for k, v in prob_map.items()},
        'comparisons': {
            'hr_diff': round(((hr - avg_hr) / avg_hr) * 100, 1) if avg_hr else 0,
            'spo2_diff': round(((spo2 - avg_spo2) / avg_spo2) * 100, 1) if avg_spo2 else 0,
            'temp_diff': round(((temp - avg_temp) / avg_temp) * 100, 1) if avg_temp else 0,
            'bp_diff': round(((bp - avg_bp) / avg_bp) * 100, 1) if avg_bp else 0,
        },
        'timestamp': datetime.now().strftime('%H:%M:%S'),
    })


@app.route('/api/predict_manual', methods=['POST'])
@login_required
def api_predict_manual():
    user = get_user_by_id(session['user_id'])
    profile = get_health_profile(session['user_id'])

    data = request.json
    hr = float(data.get('heart_rate', 75))
    spo2 = float(data.get('spo2', 98))
    temp = float(data.get('temperature', 36.5))
    bp = float(data.get('bp', 120))
    age_val = user['age'] or 45

    cardiac_flag = bool(profile['cardiac_history']) if profile else False
    resp_flag = bool(profile['respiratory_history']) if profile else False
    immune_flag = bool(profile['immune_history']) if profile else False

    prediction_text, prob_map = predict_issue(
        hr, spo2, temp, age_val, bp,
        cardiac_history=cardiac_flag,
        respiratory_history=resp_flag,
        immune_history=immune_flag,
    )

    health_score = compute_health_score(prob_map)
    condition = derive_condition_label(prob_map)

    # 🚨 Emergency Notification Check (also for manual inputs)
    check_and_trigger_emergency(session['user_id'], hr, spo2, temp, bp, condition)

    # Log to database for historical tracking
    log_vitals(session['user_id'], hr, spo2, temp, bp,
               health_score, prediction_text, condition)

    return jsonify({
        'heart_rate': hr,
        'spo2': spo2,
        'temperature': temp,
        'bp': bp,
        'health_score': health_score,
        'prediction': prediction_text,
        'condition': condition,
        'prob_map': {k: round(float(v) * 100, 1) for k, v in prob_map.items()},
        'timestamp': datetime.now().strftime('%H:%M:%S'),
    })


@app.route('/api/history', methods=['GET'])
@login_required
def api_history():
    recent = get_recent_vitals(session['user_id'], limit=30)
    data = []
    for r in reversed(recent):
        data.append({
            'heart_rate': r['heart_rate'],
            'spo2': r['spo2'],
            'temperature': r['temperature'],
            'bp': r['bp'],
            'health_score': r['health_score'],
            'timestamp': r['logged_at'][-8:] if r['logged_at'] else '',
        })
    return jsonify(data)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    print("\n🚀 Antigravity Health Monitor starting...")
    print("   Open http://127.0.0.1:5000 in your browser\n")
    app.run(debug=True, port=5000)
