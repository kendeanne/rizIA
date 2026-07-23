import { useAuth } from "../context/AuthContext";
import "./Layout.css";

export default function EnTete({ titre }) {
  const { user, deconnexion } = useAuth();

  return (
    <header className="en-tete">
      <div className="en-tete-marque">
        <span aria-hidden="true">🌾</span>
        <span>RizIA</span>
      </div>
      <h2 className="en-tete-titre">{titre}</h2>
      <div className="en-tete-utilisateur">
        <span>{user?.nom}</span>
        <button className="bouton-lien" onClick={deconnexion}>Se déconnecter</button>
      </div>
    </header>
  );
}
