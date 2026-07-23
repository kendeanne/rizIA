import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import RouteProtegee from "./components/RouteProtegee";
import Login from "./pages/Login";
import EspaceAgriculteur from "./pages/EspaceAgriculteur";
import EspaceAdmin from "./pages/EspaceAdmin";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/connexion" element={<Login />} />
          <Route
            path="/"
            element={
              <RouteProtegee roleRequis="agriculteur">
                <EspaceAgriculteur />
              </RouteProtegee>
            }
          />
          <Route
            path="/admin"
            element={
              <RouteProtegee roleRequis="admin">
                <EspaceAdmin />
              </RouteProtegee>
            }
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
