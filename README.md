# RizIA — squelette de projet (sans capteurs physiques)

Système intelligent de pilotage de l'irrigation du riz — Vallée du
Fleuve Sénégal. Ce squelette permet de développer et démontrer tout le
système sans capteurs physiques : un simulateur Python remplace la
couche terrain (C1) en publiant sur les mêmes topics MQTT qu'un vrai
capteur ESP32.

## Architecture

| Couche | Rôle | Techno |
|---|---|---|
| C1 | Terrain IoT (simulé) | Python + paho-mqtt |
| C2 | Communication | MQTT (Mosquitto) |
| C3 | Traitement IA | Python (FastAPI) + InfluxDB + PostgreSQL |
| C4 | Application | React (PWA) |

## Justification du choix InfluxDB (vs MongoDB suggéré dans la fiche projet)

InfluxDB est une base spécialisée séries temporelles, plus adaptée aux
mesures capteurs horodatées à haute fréquence (compression, requêtes
d'agrégation temporelle natives type `range()`/`aggregateWindow()`) que
MongoDB, qui reste un choix généraliste correct mais moins optimisé
pour ce cas d'usage précis. PostgreSQL reste utilisé pour les données
relationnelles (parcelles, utilisateurs, sessions d'irrigation), donc
la consigne "bases de données (MongoDB, PostgreSQL)" est respectée
dans son esprit (une base NoSQL + une base relationnelle), avec un
choix NoSQL plus pertinent techniquement. Ce point est à justifier
oralement en soutenance de la même manière.

## Démarrage rapide

```bash
docker compose up --build
```

Services disponibles :
- MQTT broker : `localhost:1883`
- InfluxDB UI : `http://localhost:8086` (login: admin / rizia1234)
- API backend : `http://localhost:8000` (docs interactives sur `/docs`)
- PostgreSQL : `localhost:5432` (user: rizia / rizia1234, db: rizia_db)

Le simulateur démarre automatiquement et publie des mesures toutes les
10 secondes (accéléré pour le dev ; 15 min en "réel").

Vérifier que ça tourne :
```bash
curl http://localhost:8000/parcelles/P001/mesures
```

## Frontend

Voir `frontend/README.md` — à générer en local (npm) par la personne
en charge de cette couche.

## Répartition suggérée pour l'équipe

- Simulateur + MQTT (C1/C2) : 1 personne
- Ingestion + bases de données (C3) : 1-2 personnes
- Modèle IA / LSTM + Random Forest (C3) : 1-2 personnes
- Frontend React PWA (C4) : 1 personne

## Prochaines étapes

1. Faire tourner le simulateur quelques jours simulés pour constituer
   un historique dans InfluxDB
2. Extraire cet historique, entraîner le modèle LSTM + Random Forest
   (notebook Jupyter séparé, hors de ce squelette)
3. Brancher le modèle entraîné dans `backend/app/main.py`
   (`/parcelles/{id}/prediction`)
4. Construire les pages du dashboard React
