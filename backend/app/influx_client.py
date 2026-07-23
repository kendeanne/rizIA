import os

from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "rizia")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "mesures_capteurs")

_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
_write_api = _client.write_api(write_options=SYNCHRONOUS)
_query_api = _client.query_api()


def ecrire_mesure(parcelle_id: str, type_capteur: str, valeur: float, unite: str, qualite: str, horodatage=None):
    point = (
        Point("mesure_capteur")
        .tag("parcelle_id", parcelle_id)
        .tag("type_capteur", type_capteur)
        .tag("qualite", qualite)
        .field("valeur", float(valeur))
        .field("unite", unite)
    )
    if horodatage:
        point = point.time(horodatage)
    _write_api.write(bucket=INFLUX_BUCKET, record=point)


def lire_dernieres_valeurs(parcelle_id: str):
    """Retourne {type_capteur: derniere_valeur} pour une parcelle -- utilisé par la prédiction."""
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -6h)
      |> filter(fn: (r) => r["_measurement"] == "mesure_capteur")
      |> filter(fn: (r) => r["parcelle_id"] == "{parcelle_id}")
      |> filter(fn: (r) => r["_field"] == "valeur")
      |> last()
    '''
    tables = _query_api.query(query)
    resultat = {}
    for table in tables:
        for record in table.records:
            resultat[record.values.get("type_capteur")] = record.get_value()
    return resultat


def lire_dernieres_mesures(parcelle_id: str, heures: int = 24):
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -{heures}h)
      |> filter(fn: (r) => r["_measurement"] == "mesure_capteur")
      |> filter(fn: (r) => r["parcelle_id"] == "{parcelle_id}")
      |> filter(fn: (r) => r["_field"] == "valeur")
    '''
    tables = _query_api.query(query)
    resultats = []
    for table in tables:
        for record in table.records:
            resultats.append({
                "type_capteur": record.values.get("type_capteur"),
                "valeur": record.get_value(),
                "horodatage": record.get_time().isoformat(),
            })
    return resultats
