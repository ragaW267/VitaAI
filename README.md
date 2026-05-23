# DEVHUB_DAR (DocBot / AI Health Monitoring Platform)

## Overview
DEVHUB_DAR is a full-stack Flask-based AI-powered health monitoring web application designed to monitor patient vitals, analyze health conditions using machine learning, maintain historical health records, and trigger emergency notifications.

This project combines web development, database management, machine learning deployment, dashboard analytics, and third-party communication APIs into a single application.

---

## Core Features

### 1. User Authentication
Secure user account management with:
- User registration
- Login/logout functionality
- Session management
- Persistent user records in database

This allows personalized tracking for each user.

---

### 2. Health Profile Onboarding
Users can provide medical background information including:
- Age
- Cardiac history
- Respiratory conditions
- Diabetes
- Smoking habits
- Exercise frequency
- Immune/health conditions

These factors are used to improve prediction relevance.

---

### 3. Real-Time Vital Monitoring
The application accepts health metric inputs such as:
- Heart Rate
- Blood Pressure
- Body Temperature
- SpO2 (oxygen saturation)
- Other health indicators depending on implementation

These values are processed for risk analysis.

---

### 4. AI / Machine Learning Health Prediction
Integrated machine learning model predicts possible health concerns.

Uses:
- Pretrained model (`health_model.pkl`)
- Preprocessing pipeline (`preprocessor.pkl`)
- Health dataset (`final_health_dataset.csv`)

ML stack:
- Scikit-learn
- Pandas
- NumPy
- Joblib

Prediction pipeline:
1. Accept user health data
2. Preprocess inputs
3. Apply trained ML model
4. Return health risk assessment

---

### 5. Dashboard Analytics
Interactive dashboard functionality includes:
- Health history logs
- Recent measurements
- Average statistics
- Trend visualization
- Prediction history
- User health summaries

Frontend chart rendering likely uses JavaScript chart libraries.

---

### 6. Emergency Call Feature (Voice Alerts)
Yes, this project includes an emergency call capability.

Emergency communication is implemented using **Twilio Voice API**.

Expected behavior:
- Detect dangerous health conditions
- Trigger automated emergency voice calls
- Contact a configured emergency phone number

Required environment variables:
```env
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+123456789
EMERGENCY_PHONE_NUMBER=+919876543210
```

Important notes:
- Twilio trial accounts may require verified numbers
- Paid Twilio plan may be needed for unrestricted calls
- Correct API credentials are required
- Feature exists in code, but must be configured before use

Implementation files:
- `notifications.py`
- Flask app integration logic

This is actual voice calling, not just SMS notifications.

---

## Project Structure

```text
DEVHUB_DAR/
│
├── app.py                  # Main Flask application
├── database.py             # Database operations
├── predict.py              # Prediction logic
├── preprocess.py           # Data preprocessing
├── train.py                # Model training
├── notifications.py        # Emergency voice call integration
│
├── models/
│   ├── health_model.pkl
│   └── preprocessor.pkl
│
├── data/
│   └── final_health_dataset.csv
│
├── templates/             # HTML templates
├── static/                # CSS / JS / assets
│
├── requirements.txt
└── README.md
```

---

## Technology Stack

### Backend
- Python
- Flask
- SQLite

### Machine Learning
- Scikit-learn
- Pandas
- NumPy
- Joblib

### Frontend
- HTML
- CSS
- JavaScript
- Chart libraries

### Communication APIs
- Twilio Voice API

---

## Installation Guide

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/DEVHUB_DAR.git
cd DEVHUB_DAR
```

Or extract ZIP manually.

---

### 2. Create Virtual Environment

Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

### 4. Configure Environment Variables
Create a `.env` file:

```env
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
EMERGENCY_PHONE_NUMBER=
```

---

### 5. Run Application
```bash
python app.py
```

Open browser:
```text
http://127.0.0.1:5000
```

---

## Typical Workflow
1. Register account
2. Login
3. Complete health profile
4. Enter health metrics
5. Run prediction
6. View dashboard insights
7. Trigger emergency call if critical thresholds are reached

---

## Strengths
- Full-stack architecture
- Real-world healthcare use case
- Machine learning integration
- Database-backed persistence
- Dashboard analytics
- Emergency communication feature
- Good academic portfolio project

---

## Suggested Improvements
Potential enhancements:
- Stronger password hashing (bcrypt / werkzeug)
- Docker deployment
- Cloud deployment (Render / Railway / Azure)
- REST API support
- Better input validation
- Unit testing
- Live sensor integration
- Role-based access (doctor/patient/admin)
- SMS/email fallback alerts

---

## GitHub Recommendations
Do NOT commit:
```gitignore
venv/
__pycache__/
*.pyc
.env
*.db
instance/
```

---

## License
Recommended: MIT License

---

## Portfolio Value
This is a strong engineering student showcase project because it demonstrates:
- Web development
- Machine learning deployment
- Database design
- API integration
- Real-world problem solving
- End-to-end application building
