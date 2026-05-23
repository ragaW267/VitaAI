import os 
import joblib
from data_loader import load_data
from preprocess import HealthPreprocessor
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
def run_training():
    if not os.path.exists('models'):
        os.makedirs('models')
        print("Created missing 'models' directory.")
    df = load_data('data/final_health_dataset.csv')
    preprocessor = HealthPreprocessor()
    X, y = preprocessor.prepare_data(df, training=True)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
    model = RandomForestClassifier(n_estimators=100)
    model.fit(X_train, y_train)
    joblib.dump(model, 'models/health_model.pkl')
    joblib.dump(preprocessor, 'models/preprocessor.pkl')
    print("SUCCESS: Model Training Complete and files saved!")
if __name__ == "__main__":
    print("Script started...")
    run_training()