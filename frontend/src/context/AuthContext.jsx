import { createContext, useContext, useEffect, useState } from "react";
import api from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [chargement, setChargement] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("rizia_token");
    if (!token) {
      setChargement(false);
      return;
    }
    api
      .get("/me")
      .then((res) => setUser(res.data))
      .catch(() => localStorage.removeItem("rizia_token"))
      .finally(() => setChargement(false));
  }, []);

  async function connexion(email, mot_de_passe) {
    const res = await api.post("/auth/login", { email, mot_de_passe });
    localStorage.setItem("rizia_token", res.data.access_token);
    const profil = await api.get("/me");
    setUser(profil.data);
    return profil.data;
  }

  function deconnexion() {
    localStorage.removeItem("rizia_token");
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, chargement, connexion, deconnexion }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
