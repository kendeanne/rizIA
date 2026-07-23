import "./ParcelleCard.css";

const LABELS_STADE = {
  tallage: "Tallage",
  montaison: "Montaison",
  floraison: "Floraison",
};

function niveauHumidite(humidite, cible) {
  if (humidite == null) return "inconnu";
  const ecart = cible - humidite;
  if (ecart > 10) return "critique";
  if (ecart > 3) return "surveiller";
  return "correct";
}

const LABELS_NIVEAU = {
  critique: "Irrigation urgente",
  surveiller: "À surveiller",
  correct: "Bien hydratée",
  inconnu: "Données indisponibles",
};

export default function ParcelleCard({ parcelle, humiditeActuelle, onClick }) {
  const niveau = niveauHumidite(humiditeActuelle, parcelle.humidite_cible);

  return (
    <button className="carte-parcelle" onClick={onClick}>
      <div className={`pastille pastille-${niveau}`} aria-hidden="true" />
      <div className="carte-parcelle-contenu">
        <div className="carte-parcelle-entete">
          <h3>{parcelle.nom}</h3>
          <span className="badge-stade">{LABELS_STADE[parcelle.stade] || parcelle.stade}</span>
        </div>
        <p className="carte-parcelle-etat">{LABELS_NIVEAU[niveau]}</p>
        <p className="carte-parcelle-detail">
          {humiditeActuelle != null
            ? `Humidité du sol : ${humiditeActuelle.toFixed(1)}% (cible ${parcelle.humidite_cible}%)`
            : "En attente de mesures"}
        </p>
      </div>
      <span className="carte-parcelle-fleche" aria-hidden="true">→</span>
    </button>
  );
}
