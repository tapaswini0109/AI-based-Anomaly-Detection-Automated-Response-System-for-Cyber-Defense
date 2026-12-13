import pandas as pd
import matplotlib.pyplot as plt
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, confusion_matrix

# Load & Prepare Data
try:
    df = pd.read_csv("data/Event_occurrence_matrix.csv")
except FileNotFoundError:
    print("Error: Make sure 'Event_occurrence_matrix.csv' is in a 'data' subfolder.")
    exit()

df.columns = df.columns.str.strip()
df["Label"] = df["Label"].map({"Success": 0, "Fail": 1})

# Keep all original numeric feature columns for now
feature_cols = [c for c in df.columns if c.startswith("E") and pd.api.types.is_numeric_dtype(df[c])]
X_full = df[feature_cols]
y_full = df["Label"]

# Split Data
X_train, X_test, y_train, y_test = train_test_split(X_full, y_full, test_size=0.2, random_state=42, stratify=y_full)


#Feature Selection ONLY on Training Data

selector_rf = RandomForestClassifier(n_estimators=100, random_state=42)
selector_rf.fit(X_train, y_train)
importances = pd.Series(selector_rf.feature_importances_, index=feature_cols)
top_features = importances.sort_values(ascending=False).head(10).index.tolist()
print("Top 10 features selected (from training data only):", top_features)

# Reduce the datasets to only the top features
X_train = X_train[top_features]
X_test = X_test[top_features]

#Scale Features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print("\n" + "="*50)
print("Model Training & Evaluation")
print("="*50 + "\n")

#Random Forest (Supervised)
print("--- 1. RandomForest Classifier ---")
rf_clf = RandomForestClassifier(
    n_estimators=200,
    max_depth=10,
    min_samples_leaf=5,
    random_state=42,
    class_weight={0:1, 1:3} # Keep class weight for imbalanced data
)
rf_clf.fit(X_train_scaled, y_train)
y_pred_rf = rf_clf.predict(X_test_scaled)

print("Classification Report (Random Forest):")
print(classification_report(y_test, y_pred_rf, target_names=['Success (0)', 'Fail (1)']))
print("Confusion Matrix (Random Forest):\n", confusion_matrix(y_test, y_pred_rf))
print("\n" + "-"*50 + "\n")

#XGBoost (Supervised)
print("--- 2. XGBoost Classifier ---")
# Calculate scale_pos_weight for XGBoost to handle imbalance
scale_pos_weight = y_train.value_counts()[0] / y_train.value_counts()[1]
xgb_clf = XGBClassifier(
    n_estimators=200,
    max_depth=10,
    random_state=42,
    scale_pos_weight=scale_pos_weight, 
    use_label_encoder=False,
    eval_metric='logloss'
)
xgb_clf.fit(X_train_scaled, y_train)
y_pred_xgb = xgb_clf.predict(X_test_scaled)

print("Classification Report (XGBoost):")
print(classification_report(y_test, y_pred_xgb, target_names=['Success (0)', 'Fail (1)']))
print("Confusion Matrix (XGBoost):\n", confusion_matrix(y_test, y_pred_xgb))
print("\n" + "-"*50 + "\n")

#Isolation Forest (Unsupervised)
print("--- 3. Isolation Forest (Unsupervised Anomaly Detection) ---")
# Contamination is the expected proportion of anomalies in the data.
# Set it to the proportion of 'Fail' labels in the training set.
contamination_rate = y_train.value_counts(normalize=True)[1]
iso_forest = IsolationForest(
    n_estimators=200,
    contamination=contamination_rate,
    random_state=42
)
iso_forest.fit(X_train_scaled)

# Predict on the test set. It returns -1 for anomalies (Fail) and 1 for inliers (Success)
y_pred_iso_raw = iso_forest.predict(X_test_scaled)

# Convert predictions to our label format: 0 for Success, 1 for Fail
y_pred_iso = [1 if pred == -1 else 0 for pred in y_pred_iso_raw]

print("Classification Report (Isolation Forest):")
print("NOTE: This model was NOT trained on labels, it found these anomalies on its own.")
print(classification_report(y_test, y_pred_iso, target_names=['Success (0)', 'Fail (1)']))
print("Confusion Matrix (Isolation Forest):\n", confusion_matrix(y_test, y_pred_iso))
print("\n" + "-"*50 + "\n")

# Save the Models and Preprocessing Objects
joblib.dump({
    "random_forest": rf_clf,
    "xgboost": xgb_clf,
    "isolation_forest": iso_forest,
    "scaler": scaler,
    "top_features": top_features
}, "models/anomaly_detection_system.pkl")
print("All models, scaler, and top features saved!")