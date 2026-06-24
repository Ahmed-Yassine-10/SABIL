import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Mode } from "./tokens";

interface ColorModeCtx {
  mode: Mode;
  toggle: () => void;
}

const Ctx = createContext<ColorModeCtx>({ mode: "light", toggle: () => {} });

function initialMode(): Mode {
  const saved = localStorage.getItem("ains-mode");
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function ColorModeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<Mode>(initialMode);

  useEffect(() => {
    localStorage.setItem("ains-mode", mode);
    document.documentElement.style.colorScheme = mode;
  }, [mode]);

  const value = useMemo(
    () => ({ mode, toggle: () => setMode((m) => (m === "light" ? "dark" : "light")) }),
    [mode]
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useColorMode = () => useContext(Ctx);
