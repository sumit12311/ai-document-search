import React, { useState } from "react";
import { api } from "../services/api";

interface LoginProps {
  onLoginSuccess: (token: string) => void;
}

export const Login: React.FC<LoginProps> = ({ onLoginSuccess }) => {
  const [isLoginTab, setIsLoginTab] = useState(true);
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsLoading(true);

    try {
      if (isLoginTab) {
        // Log in flow
        if (!username || !password) {
          throw new Error("Please enter both username/email and password.");
        }
        const data = await api.login(username, password);
        api.setToken(data.access_token);
        onLoginSuccess(data.access_token);
      } else {
        // Register flow
        if (!email || !username || !password || !confirmPassword) {
          throw new Error("All registration fields are required.");
        }
        if (password !== confirmPassword) {
          throw new Error("Passwords do not match.");
        }
        if (password.length < 8) {
          throw new Error("Password must be at least 8 characters long.");
        }
        
        await api.register(email, username, password);
        // Automatically sign the user in after registration
        const data = await api.login(username, password);
        api.setToken(data.access_token);
        onLoginSuccess(data.access_token);
      }
    } catch (err: any) {
      setError(err.message || "An unexpected authentication error occurred.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <div className="auth-card">
        <div className="auth-tabs">
          <div
            className={`auth-tab ${isLoginTab ? "active" : ""}`}
            onClick={() => {
              setIsLoginTab(true);
              setError(null);
            }}
          >
            Sign In
          </div>
          <div
            className={`auth-tab ${!isLoginTab ? "active" : ""}`}
            onClick={() => {
              setIsLoginTab(false);
              setError(null);
            }}
          >
            Register
          </div>
        </div>

        {error && <div className="error-alert">{error}</div>}

        <form onSubmit={handleSubmit}>
          {!isLoginTab && (
            <div className="form-group">
              <label htmlFor="email">Email Address</label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="e.g. sumit@example.com"
                required={!isLoginTab}
              />
            </div>
          )}

          <div className="form-group">
            <label htmlFor="username">
              {isLoginTab ? "Username or Email" : "Username"}
            </label>
            <input
              id="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={isLoginTab ? "e.g. sumituser" : "e.g. sumit_saini"}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          {!isLoginTab && (
            <div className="form-group">
              <label htmlFor="confirmPassword">Confirm Password</label>
              <input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                required={!isLoginTab}
              />
            </div>
          )}

          <button
            type="submit"
            className="btn-primary auth-btn"
            disabled={isLoading}
          >
            {isLoading ? "Authenticating..." : isLoginTab ? "Sign In" : "Create Account"}
          </button>
        </form>
      </div>
    </div>
  );
};
