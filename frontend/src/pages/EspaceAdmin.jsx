import { useEffect, useState } from "react";
import api from "../api";
import EnTete from "../components/EnTete";
import StadeProgress from "../components/StadeProgress";
import "./EspaceAdmin.css";

export default function EspaceAdmin() {
  const [onglet, setOnglet] = useState("tableau-de-bord");

  return (
    <div>
      <EnTete titre="Administration" />
      <div className="conteneur">
        <div className="onglets">
          <button
            className={onglet === "tableau-de-bord" ? "onglet actif" : "onglet"}
            onClick={() => setOnglet("tableau-de-bord")}
          >
            Tableau de bord
          </button>
          <button
            className={onglet === "utilisateurs" ? "onglet actif" : "onglet"}
            onClick={() => setOnglet("utilisateurs")}
          >
            Utilisateurs
          </button>
          <button
            className={onglet === "parcelles" ? "onglet actif" : "onglet"}
            onClick={() => setOnglet("parcelles")}
          >
            Parcelles
          </button>
        </div>

        {onglet === "tableau-de-bord" && <TableauDeBord />}
        {onglet === "utilisateurs" && <GestionUtilisateurs />}
        {onglet === "parcelles" && <GestionParcelles />}
      </div>
    </div>
  );
}

function TableauDeBord() {
  const [stats, setStats] = useState(null);
  const [enTelechargement, setEnTelechargement] = useState(false);

  useEffect(() => {
    api.get("/admin/tableau-de-bord").then((res) => setStats(res.data));
  }, []);

  async function telechargerRapport() {
    setEnTelechargement(true);
    try {
      const res = await api.get("/admin/rapport.csv", { responseType: "blob" });
      const url = URL.createObjectURL(new Blob([res.data], { type: "text/csv" }));
      const lien = document.createElement("a");
      lien.href = url;
      lien.download = "rapport_rizia.csv";
      lien.click();
      URL.revokeObjectURL(url);
    } finally {
      setEnTelechargement(false);
    }
  }

  if (!stats) return <p>Chargement...</p>;

  return (
    <div>
      <div className="grille-stats">
        <div className="carte-stat">
          <span className="stat-valeur">{stats.total_parcelles}</span>
          <span className="stat-label">Parcelles</span>
        </div>
        <div className="carte-stat">
          <span className="stat-valeur">{stats.total_agriculteurs}</span>
          <span className="stat-label">Agriculteurs</span>
        </div>
        <div className="carte-stat">
          <span className="stat-valeur">{stats.notifications_en_attente}</span>
          <span className="stat-label">Notifications en attente</span>
        </div>
        <div className="carte-stat">
          <span className="stat-valeur">{stats.notifications_acceptees}</span>
          <span className="stat-label">Irrigations déclenchées</span>
        </div>
      </div>

      <div className="carte-liste" style={{ marginTop: 20 }}>
        <h3>Répartition des parcelles par stade</h3>
        <div className="repartition-stades">
          {Object.entries(stats.repartition_stades).map(([stade, nombre]) => (
            <div key={stade} className="repartition-ligne">
              <span className="repartition-label">{stade}</span>
              <div className="repartition-barre-fond">
                <div
                  className="repartition-barre"
                  style={{ width: stats.total_parcelles ? `${(nombre / stats.total_parcelles) * 100}%` : "0%" }}
                />
              </div>
              <span className="repartition-nombre">{nombre}</span>
            </div>
          ))}
        </div>
      </div>

      <button className="bouton-principal" style={{ marginTop: 20 }} onClick={telechargerRapport} disabled={enTelechargement}>
        {enTelechargement ? "Génération..." : "Générer le rapport (CSV)"}
      </button>
    </div>
  );
}

function GestionUtilisateurs() {
  const [utilisateurs, setUtilisateurs] = useState([]);
  const [formulaire, setFormulaire] = useState({ nom: "", email: "", mot_de_passe: "", role: "agriculteur" });
  const [erreur, setErreur] = useState(null);

  function charger() {
    api.get("/admin/utilisateurs").then((res) => setUtilisateurs(res.data));
  }

  useEffect(charger, []);

  async function creer(e) {
    e.preventDefault();
    setErreur(null);
    try {
      await api.post("/admin/utilisateurs", formulaire);
      setFormulaire({ nom: "", email: "", mot_de_passe: "", role: "agriculteur" });
      charger();
    } catch (err) {
      setErreur(err.response?.data?.detail || "Erreur lors de la création");
    }
  }

  async function supprimer(id) {
    if (!confirm("Supprimer cet utilisateur ?")) return;
    await api.delete(`/admin/utilisateurs/${id}`);
    charger();
  }

  return (
    <div className="grille-admin">
      <div className="carte-liste">
        <h3>Utilisateurs ({utilisateurs.length})</h3>
        <table>
          <thead>
            <tr>
              <th>Nom</th>
              <th>Email</th>
              <th>Rôle</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {utilisateurs.map((u) => (
              <tr key={u.id}>
                <td>{u.nom}</td>
                <td>{u.email}</td>
                <td><span className={`badge-role badge-${u.role}`}>{u.role}</span></td>
                <td>
                  <button className="bouton-supprimer" onClick={() => supprimer(u.id)}>Supprimer</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <form className="carte-formulaire" onSubmit={creer}>
        <h3>Nouvel utilisateur</h3>
        <label>Nom</label>
        <input value={formulaire.nom} onChange={(e) => setFormulaire({ ...formulaire, nom: e.target.value })} required />

        <label>Email</label>
        <input type="email" value={formulaire.email} onChange={(e) => setFormulaire({ ...formulaire, email: e.target.value })} required />

        <label>Mot de passe</label>
        <input type="password" value={formulaire.mot_de_passe} onChange={(e) => setFormulaire({ ...formulaire, mot_de_passe: e.target.value })} required />

        <label>Rôle</label>
        <select value={formulaire.role} onChange={(e) => setFormulaire({ ...formulaire, role: e.target.value })}>
          <option value="agriculteur">Agriculteur</option>
          <option value="admin">Admin</option>
        </select>

        {erreur && <p className="erreur">{erreur}</p>}
        <button type="submit" className="bouton-principal">Créer</button>
      </form>
    </div>
  );
}

function GestionParcelles() {
  const [parcelles, setParcelles] = useState([]);
  const [utilisateurs, setUtilisateurs] = useState([]);
  const [parcelleOuverte, setParcelleOuverte] = useState(null);
  const [historique, setHistorique] = useState([]);
  const [humiditeParDefaut, setHumiditeParDefaut] = useState({});
  const [formulaire, setFormulaire] = useState({
    id: "", nom: "", stade: "tallage", surface_ha: "", humidite_cible: 55,
    proprietaire_id: "", date_plantation: new Date().toISOString().slice(0, 10),
  });
  const [erreur, setErreur] = useState(null);

  function charger() {
    api.get("/admin/parcelles").then((res) => setParcelles(res.data));
    api.get("/admin/utilisateurs").then((res) => setUtilisateurs(res.data.filter((u) => u.role === "agriculteur")));
    api.get("/admin/stades").then((res) => setHumiditeParDefaut(res.data.humidite_cible_par_defaut));
  }

  useEffect(charger, []);

  function changerStadeFormulaire(nouveauStade) {
    setFormulaire((f) => ({
      ...f,
      stade: nouveauStade,
      // pré-remplit l'humidité cible recommandée pour ce stade -- reste modifiable ensuite
      humidite_cible: humiditeParDefaut[nouveauStade] ?? f.humidite_cible,
    }));
  }

  async function creer(e) {
    e.preventDefault();
    setErreur(null);
    try {
      await api.post("/admin/parcelles", {
        ...formulaire,
        surface_ha: parseFloat(formulaire.surface_ha),
        humidite_cible: parseFloat(formulaire.humidite_cible),
        proprietaire_id: formulaire.proprietaire_id ? parseInt(formulaire.proprietaire_id) : null,
      });
      setFormulaire({
        id: "", nom: "", stade: "tallage", surface_ha: "", humidite_cible: 55,
        proprietaire_id: "", date_plantation: new Date().toISOString().slice(0, 10),
      });
      charger();
    } catch (err) {
      setErreur(err.response?.data?.detail || "Erreur lors de la création");
    }
  }

  async function supprimer(id) {
    if (!confirm("Supprimer cette parcelle ?")) return;
    await api.delete(`/admin/parcelles/${id}`);
    charger();
  }

  async function changerStade(id, nouveauStade) {
    await api.patch(`/admin/parcelles/${id}/stade`, { nouveau_stade: nouveauStade });
    charger();
    if (parcelleOuverte === id) ouvrirHistorique(id);
  }

  async function ouvrirHistorique(id) {
    setParcelleOuverte(parcelleOuverte === id ? null : id);
    if (parcelleOuverte !== id) {
      const res = await api.get(`/admin/parcelles/${id}/historique-stades`);
      setHistorique(res.data);
    }
  }

  return (
    <div className="grille-admin">
      <div className="carte-liste">
        <h3>Parcelles ({parcelles.length})</h3>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Nom</th>
              <th>Stade</th>
              <th>Plantée le</th>
              <th>Propriétaire</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {parcelles.map((p) => (
              <>
                <tr key={p.id} className="ligne-cliquable" onClick={() => ouvrirHistorique(p.id)}>
                  <td>{p.id}</td>
                  <td>{p.nom}</td>
                  <td>
                    <span className={`badge-stade badge-stade-${p.stade}`}>{p.stade}</span>
                    {p.stade_suggere && p.stade_suggere !== p.stade && (
                      <span className="suggestion-inline" title="Stade suggéré selon la date de plantation">
                        → {p.stade_suggere} ?
                      </span>
                    )}
                  </td>
                  <td>
                    {p.date_plantation ? new Date(p.date_plantation).toLocaleDateString("fr-FR") : "—"}
                    {p.jours_depuis_plantation != null && (
                      <span className="jours-plantation"> ({p.jours_depuis_plantation}j)</span>
                    )}
                  </td>
                  <td>{utilisateurs.find((u) => u.id === p.proprietaire_id)?.nom || "—"}</td>
                  <td onClick={(e) => e.stopPropagation()}>
                    <button className="bouton-supprimer" onClick={() => supprimer(p.id)}>Supprimer</button>
                  </td>
                </tr>
                {parcelleOuverte === p.id && (
                  <tr>
                    <td colSpan={6} className="ligne-detail">
                      <div className="detail-stade">
                        <div>
                          <span className="detail-stade-label">Changer le stade :</span>
                          <select
                            defaultValue=""
                            onClick={(e) => e.stopPropagation()}
                            onChange={(e) => e.target.value && changerStade(p.id, e.target.value)}
                          >
                            <option value="">-- choisir --</option>
                            <option value="tallage">Tallage</option>
                            <option value="montaison">Montaison</option>
                            <option value="floraison">Floraison</option>
                            <option value="maturation">Maturation</option>
                          </select>
                        </div>
                        <StadeProgress stadeActuel={p.stade} stadeSuggere={p.stade_suggere} />
                        <div className="historique-stades">
                          <span className="detail-stade-label">Historique :</span>
                          <ul>
                            {historique.map((h) => (
                              <li key={h.id}>
                                {new Date(h.change_le).toLocaleDateString("fr-FR")} — {h.ancien_stade || "création"} → {h.nouveau_stade}
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
      </div>

      <form className="carte-formulaire" onSubmit={creer}>
        <h3>Nouvelle parcelle</h3>
        <label>Identifiant (ex: P004)</label>
        <input value={formulaire.id} onChange={(e) => setFormulaire({ ...formulaire, id: e.target.value })} required />

        <label>Nom</label>
        <input value={formulaire.nom} onChange={(e) => setFormulaire({ ...formulaire, nom: e.target.value })} required />

        <label>Stade cultural initial</label>
        <select value={formulaire.stade} onChange={(e) => changerStadeFormulaire(e.target.value)}>
          <option value="tallage">Tallage</option>
          <option value="montaison">Montaison</option>
          <option value="floraison">Floraison</option>
          <option value="maturation">Maturation</option>
        </select>

        <label>Date de plantation</label>
        <input type="date" value={formulaire.date_plantation} onChange={(e) => setFormulaire({ ...formulaire, date_plantation: e.target.value })} />

        <label>Surface (ha)</label>
        <input type="number" step="0.1" value={formulaire.surface_ha} onChange={(e) => setFormulaire({ ...formulaire, surface_ha: e.target.value })} required />

        <label>Humidité cible (%) <span className="label-note">— préremplie selon le stade, ajustable</span></label>
        <input type="number" value={formulaire.humidite_cible} onChange={(e) => setFormulaire({ ...formulaire, humidite_cible: e.target.value })} required />

        <label>Propriétaire</label>
        <select value={formulaire.proprietaire_id} onChange={(e) => setFormulaire({ ...formulaire, proprietaire_id: e.target.value })}>
          <option value="">Non assignée</option>
          {utilisateurs.map((u) => (
            <option key={u.id} value={u.id}>{u.nom}</option>
          ))}
        </select>

        {erreur && <p className="erreur">{erreur}</p>}
        <button type="submit" className="bouton-principal">Créer</button>
      </form>
    </div>
  );
}
