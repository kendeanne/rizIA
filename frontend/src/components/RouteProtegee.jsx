import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function RouteProtegee({ children, roleRequis }) {
  const { user, chargement } = useAuth();

  if (chargement) return null;
  if (!user) return <Navigate to="/connexion" replace />;
  if (roleRequis && user.role !== roleRequis) {
    return <Navigate to={user.role === "admin" ? "/admin" : "/"} replace />;
  }
  return children;
}
