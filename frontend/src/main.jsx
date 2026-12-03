import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";

import "./index.css";
import "./theme.css";

function initializeTheme() {
  let savedTheme = null;

  try {
    savedTheme = localStorage.getItem("millet-plus-theme");
  } catch {
    // Use the device preference when storage is unavailable.
  }

  const prefersDark =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;

  const theme =
    savedTheme === "light" || savedTheme === "dark"
      ? savedTheme
      : prefersDark
        ? "dark"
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