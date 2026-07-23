import { useEffect, useState } from "react";
import api from "../api";
import "./NotificationBanniere.css";

const INTERVALLE_POLLING_MS = 30000;

export default function NotificationBanniere({ nomsParcelles, onOuvrirParcelle }) {
  const [notifications, setNotifications] = useState([]);
  const [enTraitement, setEnTraitement] = useState(null);
  const [erreur, setErreur] = useState(null);
  const [confirmation, setConfirmation] = useState(null);

  useEffect(() => {
    function charger() {
      api.get("/me/notifications").then((res) => setNotifications(res.data)).catch(() => {});
    }
    charger();
    const intervalle = setInterval(charger, INTERVALLE_POLLING_MS);
    return () => clearInterval(intervalle);
  }, []);

  useEffect(() => {
    if (!confirmation) return;
    const t = setTimeout(() => setConfirmation(null), 4000);
    return () => clearTimeout(t);
  }, [confirmation]);

  async function repondre(id, action, nomParcelle) {
    setEnTraitement(id);
    setErreur(null);
    try {
      await api.post(`/me/notifications/${id}/reponse`, { action });
      setNotifications((prev) => prev.filter((n) => n.id !== id));
      const heure = new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
      setConfirmation(
        action === "accepter"
          ? `Irrigation déclenchée pour ${nomParcelle} à ${heure}.`
          : `Recommandation ignorée pour ${nomParcelle}.`
      );
    } catch (err) {
      console.error("Erreur réponse notification:", err.response?.status, err.response?.data);
      setErreur(
        err.response?.data?.detail
          ? `Erreur : ${err.response.data.detail}`
          : "Erreur de connexion au serveur. Vérifiez que le backend tourne."
      );
    } finally {
      setEnTraitement(null);
    }
  }

  if (notifications.length === 0 && !erreur && !confirmation) return null;

  return (
    <div className="pile-notifications">
      {erreur && <div className="banniere-erreur">{erreur}</div>}
      {confirmation && <div className="banniere-confirmation">✓ {confirmation}</div>}
      {notifications.map((n) => (
        <div key={n.id} className="banniere-notification">
          <div className="banniere-icone" aria-hidden="true">💧</div>
          <div
            className="banniere-texte"
            role={onOuvrirParcelle ? "button" : undefined}
            tabIndex={onOuvrirParcelle ? 0 : undefined}
            onClick={() => onOuvrirParcelle?.(n.parcelle_id)}
            style={onOuvrirParcelle ? { cursor: "pointer" } : undefined}
          >
            <p className="banniere-titre">
              {nomsParcelles?.[n.parcelle_id] || n.parcelle_id} a besoin d'irrigation
            </p>
            <p className="banniere-detail">
              {n.volume_m3} m³ recommandés (≈ {n.duree_min} min)
            </p>
          </div>
          <div className="banniere-actions">
            <button
              className="banniere-bouton banniere-bouton-accepter"
              disabled={enTraitement === n.id}
              onClick={() => repondre(n.id, "accepter", nomsParcelles?.[n.parcelle_id] || n.parcelle_id)}
            >
              Déclencher
            </button>
            <button
              className="banniere-bouton banniere-bouton-refuser"
              disabled={enTraitement === n.id}
              onClick={() => repondre(n.id, "refuser", nomsParcelles?.[n.parcelle_id] || n.parcelle_id)}
            >
              Ignorer
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
