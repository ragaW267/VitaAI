import pandas as pd

def load_data(filepath='data/final_health_dataset.csv'):
    print(f"--- Loading data from {filepath} ---")
    return pd.read_csv(filepath)