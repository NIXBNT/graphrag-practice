"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { personas } from "./demo-data";
import { api, EMPTY_HOME, loadResources, readAdminContext, storeAdminContext } from "./api";
import { hasGlobalAdminClaim, isCognitoMode } from "./auth";
import type { AdminContext, AdminTenant, HomeSummary, Persona, PersonaId } from "./types";

interface AppState {
  persona: Persona;
  setPersona: (id: PersonaId) => void;
  data: HomeSummary;
  mode: "loading" | "live" | "unavailable";
  notice?: string;
  refresh: () => Promise<void>;
  adminContext?: AdminContext;
  adminTenants: AdminTenant[];
  loadAdminTenants: () => Promise<void>;
  enterAdminContext: (tenantId: string, reason: string) => Promise<void>;
  exitAdminContext: () => Promise<void>;
}

const Context = createContext<AppState | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  // Cognito's provisioned POC user maps to the seeded assessor-demo identity.
  // Local persona selection is a development-only concern and must not leak into
  // an authenticated AWS session's displayed identity or capability-aware UI.
  const [personaId, setPersonaId] = useState<PersonaId>(isCognitoMode ? "assessor" : "steward");
  const [data, setData] = useState<HomeSummary>(EMPTY_HOME);
  const [mode, setMode] = useState<AppState["mode"]>("loading");
  const [notice, setNotice] = useState<string>();
  const [adminContext, setAdminContext] = useState<AdminContext>();
  const [adminTenants, setAdminTenants] = useState<AdminTenant[]>([]);
  const persona = personas.find((candidate) => candidate.id === personaId) ?? personas[0];

  useEffect(() => {
    setAdminContext(readAdminContext());
    if (isCognitoMode && hasGlobalAdminClaim()) { setPersonaId("admin"); return; }
    if (isCognitoMode) { setPersonaId("assessor"); return; }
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
    if (id !== "admin") { storeAdminContext(); setAdminContext(undefined); }
    localStorage.setItem("governed-persona", id);
    setPersonaId(id);
  };

  const loadAdminTenants = useCallback(async () => {
    setAdminTenants(await api.adminTenants(persona));
  }, [persona]);

  const enterAdminContext = useCallback(async (tenantId: string, reason: string) => {
    const context = await api.enterAdminContext(tenantId, reason, persona);
    storeAdminContext(context); setAdminContext(context);
    const result = await loadResources(persona); setData(result.data); setMode(result.mode); setNotice(result.error);
  }, [persona]);

  const exitAdminContext = useCallback(async () => {
    await api.exitAdminContext(persona); storeAdminContext(); setAdminContext(undefined);
    setData(EMPTY_HOME);
  }, [persona]);

  const value = useMemo(() => ({ persona, setPersona: switchPersona, data, mode, notice, refresh, adminContext, adminTenants, loadAdminTenants, enterAdminContext, exitAdminContext }), [persona, data, mode, notice, refresh, adminContext, adminTenants, loadAdminTenants, enterAdminContext, exitAdminContext]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useApp() {
  const context = useContext(Context);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
}
