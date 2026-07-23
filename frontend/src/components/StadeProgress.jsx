import "./StadeProgress.css";

const ETAPES = [
  { id: "tallage", label: "Tallage" },
  { id: "montaison", label: "Montaison" },
  { id: "floraison", label: "Floraison" },
  { id: "maturation", label: "Maturation" },
];

export default function StadeProgress({ stadeActuel, stadeSuggere }) {
  const indexActuel = ETAPES.findIndex((e) => e.id === stadeActuel);

  return (
    <div className="stade-progress">
      <div className="stade-progress-ligne">
        {ETAPES.map((etape, i) => (
          <div key={etape.id} className="stade-etape">
            <div className="stade-ligne-conteneur">
              {i > 0 && <div className={`stade-ligne ${i <= indexActuel ? "stade-ligne-remplie" : ""}`} />}
            </div>
            <div className={`stade-point ${i <= indexActuel ? "stade-point-atteint" : ""} ${i === indexActuel ? "stade-point-actuel" : ""}`} />
            <span className={`stade-label ${i === indexActuel ? "stade-label-actuel" : ""}`}>{etape.label}</span>
          </div>
        ))}
      </div>
      {stadeSuggere && stadeSuggere !== stadeActuel && (
        <p className="stade-suggestion">
          Suggestion basée sur la date de plantation : <strong>{stadeSuggere}</strong>
        </p>
      )}
    </div>
  );
}
