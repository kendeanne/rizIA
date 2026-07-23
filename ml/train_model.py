"""
Entraîne un Random Forest pour prédire le volume d'irrigation nécessaire
(en m3) à partir des mesures capteurs. Sauvegarde le modèle pour usage
dans l'API backend.
"""

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

FEATURES = ["stade_code", "surface_ha", "heure", "temperature",
            "humidite_sol", "ph", "hygrometrie", "pluviometrie"]
TARGET = "volume_irrigation_m3"

df = pd.read_csv("historique_simule.csv")

X = df[FEATURES]
y = df[TARGET]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

modele = RandomForestRegressor(
    n_estimators=200,
    max_depth=12,
    random_state=42,
    n_jobs=-1,
)
modele.fit(X_train, y_train)

y_pred = modele.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(f"MAE  : {mae:.3f} m3")
print(f"R2   : {r2:.3f}")

importances = pd.Series(modele.feature_importances_, index=FEATURES).sort_values(ascending=False)
print("\nImportance des variables :")
print(importances)

joblib.dump({"modele": modele, "features": FEATURES}, "modele_irrigation.joblib")
print("\nModèle sauvegardé -> modele_irrigation.joblib")
