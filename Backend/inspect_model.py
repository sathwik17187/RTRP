import joblib

try:
    model = joblib.load('football_injury_model.pkl')
    print("Model loaded successfully:", type(model))
    if hasattr(model, 'feature_names_in_'):
        print("Expected features:", list(model.feature_names_in_))
    else:
        print("Model doesn't expose feature_names_in_. Maybe it's a pipeline?")
        
    encoders = joblib.load('label_encoders.pkl')
    print("Encoders loaded:", list(encoders.keys()))
except Exception as e:
    print("Error:", e)
