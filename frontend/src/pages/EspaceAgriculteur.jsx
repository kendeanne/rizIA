import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import api from "../api";
import EnTete from "../components/EnTete";
import ParcelleCard from "../components/ParcelleCard";
import StadeProgress from "../components/StadeProgress";
import NotificationBanniere from "../components/NotificationBanniere";
import "./EspaceAgriculteur.css";

export default function EspaceAgriculteur() {
  const [parcelles, setParcelles] = useState([]);
  const [dernieresHumidites, setDernieresHumidites] = useState({});
  const [parcelleActive, setParcelleActive] = useState(null);
  const [mesures, setMesures] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [historiqueIrrigation, setHistoriqueIrrigation] = useState([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState(null);

  useEffect(() => {
    api
      .get("/me/parcelles")
      .then(async (res) => {
        setParcelles(res.data);
        // on récupère l'humidité actuelle de chaque parcelle pour les pastilles de couleur
        const entrees = await Promise.all(
          res.data.map(async (p) => {
            try {
              const m = await api.get(`/parcelles/${p.id}/mesures`, { params: { heures: 1 } });
              const humidite = m.data.filter((x) => x.type_capteur === "humidite_sol").at(-1);
              return [p.id, humidite ? humidite.valeur : null];
            } catch {
              return [p.id, null];
            }
          })
        );
        setDernieresHumidites(Object.fromEntries(entrees));
      })
      .catch(() => setErreur("Impossible de charger vos parcelles."))
      .finally(() => setChargement(false));
  }, []);

  function ouvrirParcelle(parcelle) {
    setParcelleActive(parcelle);
    setMesures([]);
    setPrediction(null);
    setHistoriqueIrrigation([]);

    api.get(`/parcelles/${parcelle.id}/mesures`, { params: { heures: 24 } }).then((res) => {
      const humidites = res.data
        .filter((m) => m.type_capteur === "humidite_sol")
        .map((m) => ({
          heure: new Date(m.horodatage).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }),
          valeur: m.valeur,
        }));
      setMesures(humidites);
    });

    api.get(`/parcelles/${parcelle.id}/prediction`).then((res) => setPrediction(res.data));

    api.get("/me/irrigations/historique").then((res) => {
      setHistoriqueIrrigation(res.data.filter((n) => n.parcelle_id === parcelle.id));
    });
  }

  if (chargement) return <PageChargement />;

  return (
    <div>
      <EnTete titre="Mes parcelles" />
      <NotificationBanniere
        nomsParcelles={Object.fromEntries(parcelles.map((p) => [p.id, p.nom]))}
        onOuvrirParcelle={(parcelleId) => {
          const parcelle = parcelles.find((p) => p.id === parcelleId);
          if (parcelle) ouvrirParcelle(parcelle);
        }}
      />
      <div className="conteneur">
        {erreur && <p className="erreur">{erreur}</p>}

        {!parcelleActive && (
          <>
            {parcelles.length === 0 ? (
              <EtatVide />
            ) : (
              parcelles.map((p) => (
                <ParcelleCard
                  key={p.id}
                  parcelle={p}
                  humiditeActuelle={dernieresHumidites[p.id]}
                  onClick={() => ouvrirParcelle(p)}
                />
              ))
            )}
          </>
        )}

        {parcelleActive && (
          <div className="detail-parcelle">
            <button className="bouton-retour" onClick={() => setParcelleActive(null)}>
              ← Retour aux parcelles
            </button>

            <h2>{parcelleActive.nom}</h2>
            <p className="detail-sous-titre">
              {parcelleActive.surface_ha} ha · stade {parcelleActive.stade}
            </p>
            <p className="detail-dates">
              {parcelleActive.date_plantation && (
                <>Plantée le {new Date(parcelleActive.date_plantation).toLocaleDateString("fr-FR")}
                  {parcelleActive.jours_depuis_plantation != null && ` (${parcelleActive.jours_depuis_plantation} jours)`}
                  {" · "}
                </>
              )}
              Ajoutée au système le {new Date(parcelleActive.cree_le).toLocaleDateString("fr-FR")}
            </p>

            <div className="carte-prediction">
              <h3>Avancement du cycle cultural</h3>
              <StadeProgress stadeActuel={parcelleActive.stade} stadeSuggere={parcelleActive.stade_suggere} />
            </div>

            <div className="carte-prediction">
              <h3>Prédiction d'irrigation</h3>
              {prediction ? (
                prediction.erreur ? (
                  <p className="prediction-erreur">{prediction.erreur}</p>
                ) : (
                  <div className="prediction-chiffres">
                    <div>
                      <span className="prediction-valeur">{prediction.volume_m3}</span>
                      <span className="prediction-unite">m³</span>
                    </div>
                    <div className="prediction-details-secondaires">
                      <p>≈ {prediction.duree_min} min d'irrigation, sur les {prediction.horizon_h}h à venir</p>
                      <p className="prediction-debit">Débit estimé : {prediction.debit_m3_h} m³/h</p>
                    </div>
                  </div>
                )
              ) : (
                <p>Calcul en cours...</p>
              )}
            </div>

            <div className="carte-graphique">
              <h3>Humidité du sol — dernières 24h</h3>
              {mesures.length > 0 ? (
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={mesures}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--ligne)" />
                    <XAxis dataKey="heure" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
                    <YAxis tick={{ fontSize: 11 }} domain={[0, 100]} unit="%" />
                    <Tooltip />
                    <Line type="monotone" dataKey="valeur" stroke="var(--riz-vert)" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <p>Pas encore assez de mesures pour cette parcelle.</p>
              )}
            </div>

            {historiqueIrrigation.length > 0 && (
              <div className="carte-graphique">
                <h3>Historique de vos décisions d'irrigation</h3>
                <ul className="liste-historique-irrigation">
                  {historiqueIrrigation.map((n) => (
                    <li key={n.id} className={`historique-item historique-${n.statut}`}>
                      <div className="historique-item-entete">
                        <span className="historique-statut-badge">
                          {n.statut === "acceptee" ? "Déclenchée" : "Ignorée"}
                        </span>
                        <span className="historique-date">
                          {new Date(n.cree_le).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}
                        </span>
                      </div>
                      <p className="historique-volume">{n.volume_m3} m³ recommandés</p>
                      {n.statut === "acceptee" && (
                        <p className="historique-avant-apres">
                          Humidité : {n.humidite_avant != null ? `${n.humidite_avant.toFixed(1)}%` : "—"}
                          {" → "}
                          {n.humidite_apres != null ? `${n.humidite_apres.toFixed(1)}%` : "en cours..."}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function EtatVide() {
  return (
    <div className="etat-vide">
      <p>Aucune parcelle ne vous est encore assignée.</p>
      <p className="etat-vide-detail">Contactez votre administrateur pour qu'il vous en attribue une.</p>
    </div>
  );
}

function PageChargement() {
  return (
    <div className="conteneur">
      <p>Chargement de vos parcelles...</p>
    </div>
  );
}
