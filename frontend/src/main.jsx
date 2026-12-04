import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";

import "./index.css";
import "./theme.css";

const THEME_KEY = "millet-plus-theme-v2";

function initializeTheme() {
  let savedTheme = null;

  try {
    savedTheme = localStorage.getItem(THEME_KEY);
  } catch {
    // Use light theme when storage is unavailable.
  }

  const theme =
    savedTheme === "light" || savedTheme === "dark"
      ? savedTheme
      : "light";

  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
}

initializeTheme();

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);