"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { demoHome, personas } from "./demo-data";
import { loadResources } from "./api";
import type { HomeSummary, Persona, PersonaId } from "./types";

interface AppState {
  persona: Persona;
  setPersona: (id: PersonaId) => void;
  data: HomeSummary;
  mode: "loading" | "live" | "demo";
  notice?: string;
  refresh: () => Promise<void>;
}

const Context = createContext<AppState | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [personaId, setPersonaId] = useState<PersonaId>("steward");
  const [data, setData] = useState<HomeSummary>(demoHome);
  const [mode, setMode] = useState<AppState["mode"]>("loading");
  const [notice, setNotice] = useState<string>();
  const persona = personas.find((candidate) => candidate.id === personaId) ?? personas[0];

  useEffect(() => {
    const stored = localStorage.getItem("governed-persona") as PersonaId | null;
    if (stored && personas.some((candidate) => candidate.id === stored)) setPersonaId(stored);
  }, []);

  const refresh = useCallback(async () => {
    setMode("loading");
    const result = await loadResources(persona);
    setData(result.data);
    setMode(result.mode);
    setNotice(result.error);
  }, [persona]);

  useEffect(() => { void refresh(); }, [refresh]);

  const switchPersona = (id: PersonaId) => {
    localStorage.setItem("governed-persona", id);
    setPersonaId(id);
  };

  const value = useMemo(() => ({ persona, setPersona: switchPersona, data, mode, notice, refresh }), [persona, data, mode, notice, refresh]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useApp() {
  const context = useContext(Context);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
}
