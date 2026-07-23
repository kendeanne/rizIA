import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./Login.css";

export default function Login() {
  const [email, setEmail] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [erreur, setErreur] = useState(null);
  const [envoi, setEnvoi] = useState(false);
  const { connexion } = useAuth();
  const navigate = useNavigate();

  async function soumettre(e) {
    e.preventDefault();
    setErreur(null);
    setEnvoi(true);
    try {
      const profil = await connexion(email, motDePasse);
      navigate(profil.role === "admin" ? "/admin" : "/");
    } catch {
      setErreur("Email ou mot de passe incorrect.");
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <div className="page-connexion">
      <div className="carte-connexion">
        <div className="marque">
          <span className="marque-icone" aria-hidden="true">🌾</span>
          <h1>RizIA</h1>
        </div>
        <p className="sous-titre">Pilotage intelligent de l'irrigation</p>

        <form onSubmit={soumettre}>
          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoFocus
          />

          <label htmlFor="mdp">Mot de passe</label>
          <input
            id="mdp"
            type="password"
            value={motDePasse}
            onChange={(e) => setMotDePasse(e.target.value)}
            required
          />

          {erreur && <p className="erreur" role="alert">{erreur}</p>}

          <button type="submit" className="bouton-principal" disabled={envoi}>
            {envoi ? "Connexion..." : "Se connecter"}
          </button>
        </form>
      </div>
    </div>
  );
}
