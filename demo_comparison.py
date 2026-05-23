"""
demo_comparison.py — Demonstrates how the SAME vitals produce
different diagnoses & health scores based on patient medical history.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import joblib
import pandas as pd
import random

# Load ML model once
model = joblib.load('models/health_model.pkl')
preprocessor = joblib.load('models/preprocessor.pkl')


def predict_issue(heart_rate, spo2, temp, age, bp,
                  cardiac_history=False,
                  respiratory_history=False,
                  immune_history=False):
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
            return "ALERT: Respiratory Instability for History Patient", prob_map

    if immune_history:
        if prob_map.get('infection', 0) > 0.35 or temp > 37.8:
            return "ALERT: Possible Infection (Immune History)", prob_map

    standard = preprocessor.encoder.inverse_transform(
        [model.predict(scaled_data)[0]]
    )[0]
    return f"Status: {standard} (Confidence: {max(probs)*100:.1f}%)", prob_map


def compute_health_score(prob_map):
    normal_prob = prob_map.get('normal', 0)
    stress_prob = prob_map.get('stress', 0)
    safe_prob = normal_prob + stress_prob * 0.5
    score = min(100, max(0, int(safe_prob * 100)))
    return score


def derive_condition_label(prob_map):
    top_class = max(prob_map, key=prob_map.get)
    label_map = {
        'normal': 'Normal', 'stress': 'Elevated Stress',
        'cardiac_issue': 'High Cardiac Risk', 'hypertension': 'Hypertension Risk',
        'respiratory_issue': 'Respiratory Concern', 'infection': 'Infection Risk',
        'hypothermia': 'Hypothermia Risk', 'shock': 'Shock Warning',
    }
    return label_map.get(top_class, top_class.replace('_', ' ').title())


# ═══════════════════════════════════════════════════════════════
#   DEMONSTRATION
# ═══════════════════════════════════════════════════════════════
VITALS = [
    {"label": "Scenario A: Mildly Elevated HR + Borderline BP",
     "hr": 110, "spo2": 96, "temp": 37.0, "age": 65, "bp": 135},
    {"label": "Scenario B: Low SpO2 + Normal HR",
     "hr": 78, "spo2": 93, "temp": 36.8, "age": 50, "bp": 118},
    {"label": "Scenario C: High Temp + Slightly Elevated HR",
     "hr": 100, "spo2": 97, "temp": 38.2, "age": 40, "bp": 125},
]

PROFILES = [
    {"name": "🟢 Patient with NO history",
     "cardiac": False, "respiratory": False, "immune": False},
    {"name": "❤️  Patient WITH Cardiac History",
     "cardiac": True,  "respiratory": False, "immune": False},
    {"name": "🫁 Patient WITH Respiratory History",
     "cardiac": False, "respiratory": True,  "immune": False},
    {"name": "🛡️  Patient WITH Immune History",
     "cardiac": False, "respiratory": False, "immune": True},
]

print("=" * 72)
print("  DYNAMIC PROBLEM ANALYSIS COMPARISON")
print("  Same vitals → different diagnoses based on medical history")
print("=" * 72)

for scenario in VITALS:
    print(f"\n{'─' * 72}")
    print(f"  📊 {scenario['label']}")
    print(f"     HR={scenario['hr']} bpm | SpO2={scenario['spo2']}% | "
          f"Temp={scenario['temp']}°C | Age={scenario['age']} | "
          f"BP={scenario['bp']} mmHg")
    print(f"{'─' * 72}")

    for profile in PROFILES:
        prediction, prob_map = predict_issue(
            scenario['hr'], scenario['spo2'], scenario['temp'],
            scenario['age'], scenario['bp'],
            cardiac_history=profile['cardiac'],
            respiratory_history=profile['respiratory'],
            immune_history=profile['immune'],
        )
        score = compute_health_score(prob_map)
        condition = derive_condition_label(prob_map)

        print(f"\n  {profile['name']}")
        print(f"     Health Score : {score}/100")
        print(f"     Condition    : {condition}")
        print(f"     Diagnosis    : {prediction}")

        # Show top 3 risk probabilities
        sorted_probs = sorted(prob_map.items(), key=lambda x: x[1], reverse=True)[:3]
        prob_str = " | ".join([f"{k}: {v*100:.1f}%" for k, v in sorted_probs])
        print(f"     Top Risks    : {prob_str}")

print(f"\n{'=' * 72}")
print("  KEY TAKEAWAY: The ML model produces identical probability maps,")
print("  but the predict_issue() function applies STRICTER THRESHOLDS")
print("  when medical history flags are active, triggering ALERTS earlier")
print("  than for a patient with no history.")
print("=" * 72)
