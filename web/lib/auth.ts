const AUTH_MODE = process.env.NEXT_PUBLIC_AUTH_MODE ?? "local";
const COGNITO_DOMAIN = process.env.NEXT_PUBLIC_COGNITO_DOMAIN;
const CLIENT_ID = process.env.NEXT_PUBLIC_COGNITO_CLIENT_ID;
const REDIRECT_URI = process.env.NEXT_PUBLIC_COGNITO_REDIRECT_URI;
const TOKEN_KEY = "governed-cognito-tokens";
const VERIFIER_KEY = "governed-pkce-verifier";
const STATE_KEY = "governed-oauth-state";

interface Tokens { access_token: string; id_token: string; refresh_token?: string; expires_in: number; stored_at: number }

export const isCognitoMode = AUTH_MODE === "cognito";
export const cognitoConfigured = Boolean(COGNITO_DOMAIN && CLIENT_ID && REDIRECT_URI);

function base64Url(bytes: Uint8Array) {
  let binary = "";
  bytes.forEach((byte) => { binary += String.fromCharCode(byte); });
  return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

function randomValue(bytes = 32) { const value = new Uint8Array(bytes); crypto.getRandomValues(value); return base64Url(value); }

async function sha256(value: string) { return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value))); }

function domain() { return COGNITO_DOMAIN?.replace(/\/$/, ""); }

export async function beginCognitoLogin() {
  if (!cognitoConfigured) throw new Error("Cognito browser authentication is not configured");
  const verifier = randomValue(48); const state = randomValue();
  sessionStorage.setItem(VERIFIER_KEY, verifier); sessionStorage.setItem(STATE_KEY, state);
  const query = new URLSearchParams({ client_id: CLIENT_ID!, response_type: "code", redirect_uri: REDIRECT_URI!, scope: "openid email profile", state, code_challenge_method: "S256", code_challenge: base64Url(await sha256(verifier)) });
  window.location.assign(`${domain()}/oauth2/authorize?${query}`);
}

export async function completeCognitoLogin(code: string, state: string) {
  if (!cognitoConfigured) throw new Error("Cognito browser authentication is not configured");
  const verifier = sessionStorage.getItem(VERIFIER_KEY); const expectedState = sessionStorage.getItem(STATE_KEY);
  if (!verifier || !expectedState || state !== expectedState) throw new Error("The sign-in response state could not be verified");
  const body = new URLSearchParams({ grant_type: "authorization_code", client_id: CLIENT_ID!, code, redirect_uri: REDIRECT_URI!, code_verifier: verifier });
  const response = await fetch(`${domain()}/oauth2/token`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body });
  if (!response.ok) throw new Error(`Cognito token exchange failed (${response.status})`);
  const received = await response.json() as Omit<Tokens, "stored_at">;
  sessionStorage.setItem(TOKEN_KEY, JSON.stringify({ ...received, stored_at: Date.now() }));
  sessionStorage.removeItem(VERIFIER_KEY); sessionStorage.removeItem(STATE_KEY);
  window.history.replaceState({}, "", window.location.pathname);
}

function getTokens(): Tokens | undefined {
  if (typeof window === "undefined") return undefined;
  try {
    const value = sessionStorage.getItem(TOKEN_KEY); if (!value) return undefined;
    const tokens = JSON.parse(value) as Tokens;
    if (Date.now() >= tokens.stored_at + (tokens.expires_in - 30) * 1000) { sessionStorage.removeItem(TOKEN_KEY); return undefined; }
    return tokens;
  } catch { return undefined; }
}

/** Backend validates Cognito ID tokens so tenant attributes and audience remain available. */
export function getBearerToken() { return getTokens()?.id_token; }

export function getTokenTenantId() {
  const configured = process.env.NEXT_PUBLIC_TENANT_ID;
  if (configured) return configured;
  try {
    const token = getTokens()?.id_token; if (!token) return undefined;
    const encoded = token.split(".")[1];
    const payload = JSON.parse(atob(encoded.replaceAll("-", "+").replaceAll("_", "/"))) as Record<string, unknown>;
    const tenantId = payload["custom:tenant_id"] ?? payload.tenant_id;
    return typeof tenantId === "string" ? tenantId : undefined;
  } catch { return undefined; }
}

export function hasGlobalAdminClaim() {
  try {
    const token = getTokens()?.id_token; if (!token) return false;
    const encoded = token.split(".")[1];
    const payload = JSON.parse(atob(encoded.replaceAll("-", "+").replaceAll("_", "/"))) as Record<string, unknown>;
    const claim = payload["custom:global_admin"];
    return claim === true || (typeof claim === "string" && claim.toLowerCase() === "true");
  } catch { return false; }
}

/** Used by the browser authentication gate to determine whether a session exists. */
export function hasCognitoSession() { return Boolean(getTokens()); }

export function clearTokens() { sessionStorage.removeItem(TOKEN_KEY); }

/** Clear the local session and end the Cognito Hosted UI session. */
export function beginCognitoLogout() {
  clearTokens();
  sessionStorage.removeItem(VERIFIER_KEY);
  sessionStorage.removeItem(STATE_KEY);
  if (!cognitoConfigured) {
    window.location.assign("/");
    return;
  }
  const logoutUri = `${window.location.origin}/`;
  const query = new URLSearchParams({ client_id: CLIENT_ID!, logout_uri: logoutUri });
  window.location.assign(`${domain()}/logout?${query}`);
}
