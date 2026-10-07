"use client";

import { useState, type FormEvent } from "react";
import type { Session } from "@supabase/supabase-js";
import { supabase } from "@/lib/supabase";

/** Email sign-in link for My Plan; nothing renders when Supabase is not configured. */
export function AccountPanel({ session }: { session: Session | null }) {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);

  if (!supabase) {
    return <div className="plan-note">Demo mode stores items in this browser. Configure Supabase to sign in and sync across devices.</div>;
  }
  if (session) {
    return (
      <div className="plan-note">
        Signed in as <strong>{session.user.email}</strong>. Your plan is saved to your account.{" "}
        <button className="link-button" onClick={() => void supabase!.auth.signOut()}>Sign out</button>
      </div>
    );
  }

  async function sendLink(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    const { error } = await supabase!.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: `${window.location.origin}/plan` },
    });
    setSending(false);
    setMessage(error ? error.message : "Check your email for a sign-in link.");
  }

  return (
    <form className="plan-note account-form" onSubmit={sendLink}>
      <span>Items are saved in this browser. Sign in to keep your plan across devices.</span>
      <input type="email" required placeholder="you@emory.edu" value={email} onChange={(event) => setEmail(event.target.value)} />
      <button type="submit" disabled={sending}>{sending ? "Sending…" : "Email me a sign-in link"}</button>
      {message && <span role="status">{message}</span>}
    </form>
  );
}
