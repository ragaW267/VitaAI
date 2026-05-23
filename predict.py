import joblib
import pandas as pd

model = joblib.load('models/health_model.pkl')
preprocessor = joblib.load('models/preprocessor.pkl')

def predict_issue(heart_rate, spo2, temp, age, bp, 
                  cardiac_history=False, 
                  respiratory_history=False, 
                  immune_history=False):
    
    new_data = pd.DataFrame([[heart_rate, spo2, temp, age, bp]], 
                            columns=['heart_rate', 'spo2', 'temperature', 'age', 'bp'])
    scaled_data = preprocessor.prepare_data(new_data, training=False)
    
    probs = model.predict_proba(scaled_data)[0]
    classes = preprocessor.encoder.classes_
    prob_map = dict(zip(classes, probs))

    if cardiac_history:
        if prob_map['cardiac_issue'] > 0.35:
            return f"ALERT: High Cardiac Risk Detected ({prob_map['cardiac_issue']*100:.1f}%)"
        if prob_map['hypertension'] > 0.40:
            return "WARNING: History-based Hypertension Alert"

    if respiratory_history:
        if prob_map['respiratory_issue'] > 0.30 or spo2 < 95:
            return f"ALERT: Respiratory Instability detected for History Patient"

    if immune_history:
        if prob_map['infection'] > 0.35 or temp > 37.8:
            return "ALERT: Possible Infection (Increased Sensitivity for Immune History)"

    standard_prediction = preprocessor.encoder.inverse_transform([model.predict(scaled_data)[0]])[0]
    return f"Status: {standard_prediction} (Confidence: {max(probs)*100:.1f}%)"

if __name__ == "__main__":
    print("Patient A (Cardiac History):", predict_issue(110, 96, 37.0, 65, 135, cardiac_history=True))
    print("Patient B (No History):", predict_issue(110, 96, 37.0, 65, 135, cardiac_history=False))