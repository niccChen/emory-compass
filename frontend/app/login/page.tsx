"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";

// Mirrors the database rule in supabase/migrations/20261007000000_emory_email_only.sql.
const EMORY_EMAIL = /^[^@\s]+@emory\.edu$/i;
const MIN_PASSWORD = 8;

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (!EMORY_EMAIL.test(email.trim())) {
      setError("Use your @emory.edu email address.");
      return;
    }
    if (mode === "sign-up" && password.length < MIN_PASSWORD) {
      setError(`Choose a password with at least ${MIN_PASSWORD} characters.`);
      return;
    }
    if (!supabase) {
      setError("Sign-in is not configured for this deployment.");
      return;
    }
    setBusy(true);
    const credentials = { email: email.trim().toLowerCase(), password };
    const { error: authError } = mode === "sign-in"
      ? await supabase.auth.signInWithPassword(credentials)
      : await supabase.auth.signUp(credentials);
    setBusy(false);
    if (authError) {
      // The database rejects non-Emory signups; Supabase reports that as a generic database error.
      const rejected = /emory\.edu|Database error saving new user/i.test(authError.message);
      setError(rejected ? "Only @emory.edu email addresses can use Emory Compass." : authError.message);
      return;
    }
    router.push("/plan");
  }

  return (
    <div className="content-page login-page">
      <header className="page-heading">
        <p className="eyebrow">Emory students only</p>
        <h1>{mode === "sign-in" ? "Sign in" : "Create an account"}</h1>
        <p>Use your @emory.edu email to keep My Plan across devices.</p>
      </header>
      <form className="login-form" onSubmit={submit}>
        <label>Emory email<input type="email" required autoComplete="email" placeholder="netid@emory.edu" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <label>Password<input type="password" required autoComplete={mode === "sign-in" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "sign-in" ? "Sign in" : "Create account"}</button>
        <button type="button" className="link-button" onClick={() => { setMode(mode === "sign-in" ? "sign-up" : "sign-in"); setError(""); }}>
          {mode === "sign-in" ? "New here? Create an account" : "Already have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}
