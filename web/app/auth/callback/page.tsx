"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { LoaderCircle } from "lucide-react";

/**
 * The root AuthGate performs the OAuth code exchange before this route mounts.
 * Once authenticated, replace the callback URL so refresh/back cannot replay it.
 */
export default function CognitoCallbackPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/");
  }, [router]);

  return <main className="auth-screen" aria-live="polite"><section><LoaderCircle className="spin" aria-hidden="true" /><h1>Sign in complete</h1><p>Returning to Governed Evidence…</p></section></main>;
}
