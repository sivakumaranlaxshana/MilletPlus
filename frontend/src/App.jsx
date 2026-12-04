import React, { useEffect, useState } from "react";

import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import LandingPage from "./pages/LandingPage";
import AuthPage from "./pages/AuthPage";
import FarmerDashboard from "./pages/FarmerDashboard";
import BuyerDashboard from "./pages/BuyerDashboard";
import AdminDashboard from "./pages/AdminDashboard";

const THEME_KEY = "millet-plus-theme-v2";

function ThemeToggle() {
  const [theme, setTheme] = useState(() =>
    document.documentElement.dataset.theme === "dark"
      ? "dark"
      : "light",
  );

  const dark = theme === "dark";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;

    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      // Theme switching works even without storage.
    }
  }, [theme]);

  useEffect(() => {
    function handleStorage(event) {
      if (
        event.key === THEME_KEY &&
        ["light", "dark"].includes(event.newValue)
      ) {
        setTheme(event.newValue);
      }
    }

    window.addEventListener("storage", handleStorage);

    return () => {
      window.removeEventListener("storage", handleStorage);
    };
  }, []);

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={() =>
        setTheme((current) =>
          current === "dark" ? "light" : "dark",
        )
      }
      aria-label={
        dark ? "Switch to light mode" : "Switch to dark mode"
      }
      aria-pressed={dark}
      title={dark ? "Light Mode" : "Dark Mode"}
    >
      {dark ? (
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="4" />
          <path
            d="
              M12 2v2
              M12 20v2
              M2 12h2
              M20 12h2
              M4.93 4.93l1.42 1.42
              M17.65 17.65l1.42 1.42
              M4.93 19.07l1.42-1.42
              M17.65 6.35l1.42-1.42
            "
          />
        </svg>
      ) : (
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M20.9 13a9 9 0 0 1-9.9-9.9A9 9 0 1 0 20.9 13Z" />
        </svg>
      )}
    </button>
  );
}

function NotFoundPage() {
  return (
    <main className="theme-not-found">
      <h1>404 — Page not found</h1>

      <p>The page you are looking for is not available.</p>

      <Link to="/" className="theme-home-link">
        Back to Home
      </Link>
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ThemeToggle />

      <Routes>
        <Route path="/" element={<LandingPage />} />

        <Route path="/login" element={<AuthPage />} />

        <Route path="/register" element={<AuthPage />} />

        <Route
          path="/farmer/dashboard"
          element={<FarmerDashboard />}
        />

        <Route
          path="/buyer/dashboard"
          element={<BuyerDashboard />}
        />

        <Route
          path="/admin/dashboard"
          element={<AdminDashboard />}
        />

        <Route
          path="/dashboard"
          element={
            <Navigate to="/farmer/dashboard" replace />
          }
        />

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
}