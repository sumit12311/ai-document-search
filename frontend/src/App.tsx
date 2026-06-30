import React, { useState } from "react";
import { api } from "./services/api";
import { Login } from "./components/Login";
import { Dashboard } from "./components/Dashboard";
import { ChatConsole } from "./components/ChatConsole";
import "./styles.css";

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(api.getToken());
  const [activeDocumentId, setActiveDocumentId] = useState<number | null>(null);

  const handleLoginSuccess = (newToken: string) => {
    setToken(newToken);
  };

  const handleSignOut = () => {
    api.clearToken();
    setToken(null);
    setActiveDocumentId(null);
  };

  return (
    <div className="app-container">
      {!token ? (
        <Login onLoginSuccess={handleLoginSuccess} />
      ) : !activeDocumentId ? (
        <Dashboard
          onDocumentSelect={(docId) => setActiveDocumentId(docId)}
          onSignOut={handleSignOut}
        />
      ) : (
        <ChatConsole
          docId={activeDocumentId}
          onBack={() => setActiveDocumentId(null)}
        />
      )}
    </div>
  );
};

export default App;
