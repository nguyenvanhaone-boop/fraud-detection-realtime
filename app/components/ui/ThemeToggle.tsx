"use client";

import { useState, useEffect } from "react";
import { Sun, Moon } from "lucide-react";

export function ThemeToggle() {
  const [theme, setTheme] = useState<"light" | "dark">("light");

  useEffect(() => {
    const saved = localStorage.getItem("theme") as "light" | "dark" | null;
    const initial = saved || "light";
    setTheme(initial);
    document.documentElement.setAttribute("data-theme", initial);
  }, []);

  const toggleTheme = () => {
    const newTheme = theme === "light" ? "dark" : "light";
    setTheme(newTheme);
    localStorage.setItem("theme", newTheme);
    document.documentElement.setAttribute("data-theme", newTheme);
  };

  return (
    <button
      onClick={toggleTheme}
      className="p-2 rounded-lg hover:bg-bg-muted transition-colors cursor-pointer"
      aria-label={`Chuyển sang ${theme === "light" ? "tối" : "sáng"}`}
    >
      {theme === "light" ? (
        <Moon className="w-4 h-4 text-text-secondary" strokeWidth={2} />
      ) : (
        <Sun className="w-4 h-4 text-text-secondary" strokeWidth={2} />
      )}
    </button>
  );
}
