from sklearn.preprocessing import StandardScaler, LabelEncoder
import pandas as pd

class HealthPreprocessor:
    def __init__(self):
        self.scaler = StandardScaler()
        self.encoder = LabelEncoder()

    def prepare_data(self, df, training=False):
        if training:
            X = df.drop('label', axis=1)
            y = df['label']
            X_scaled = self.scaler.fit_transform(X)
            y_encoded = self.encoder.fit_transform(y)
            return X_scaled, y_encoded
        else:
            return self.scaler.transform(df)
