"use client";

import { useEffect, useState } from "react";
import { FlaskConical, LoaderCircle, LockKeyhole } from "lucide-react";
import { beginCognitoLogin, cognitoConfigured, completeCognitoLogin, hasCognitoSession, isCognitoMode } from "@/lib/auth";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<"checking" | "authenticated" | "anonymous" | "error">(isCognitoMode ? "checking" : "authenticated");
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (!isCognitoMode) return;
    if (!cognitoConfigured) { setMessage("Cognito mode is enabled but its domain, client ID or redirect URI is missing."); setState("error"); return; }
    if (hasCognitoSession()) { setState("authenticated"); return; }
    const params = new URLSearchParams(window.location.search); const code = params.get("code"); const oauthState = params.get("state"); const error = params.get("error");
    if (error) { setMessage(params.get("error_description") ?? error); setState("error"); return; }
    if (code && oauthState) completeCognitoLogin(code, oauthState).then(() => setState("authenticated")).catch((problem: Error) => { setMessage(problem.message); setState("error"); });
    else setState("anonymous");
  }, []);
  if (state === "authenticated") return children;
  return <main className="auth-screen"><div className="auth-classification"><FlaskConical />MOCK DATA / NON-PRODUCTION</div><section><span className="auth-mark"><LockKeyhole /></span><h1>Governed Evidence</h1>{state === "checking" ? <><LoaderCircle className="spin" /><p>Completing secure sign in…</p></> : <><p>{state === "error" ? message : "Sign in with your invited account to enter the governed mock-data environment."}</p><button className="button button-primary" onClick={() => void beginCognitoLogin()}>{state === "error" ? "Try sign in again" : "Sign in"}</button></>}</section></main>;
}
