/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogIn, LogOut } from "lucide-react";
import type { Session } from "@supabase/supabase-js";
import { captureGuestBeforeLogin } from "@/lib/conversation-history";
import { supabase } from "@/lib/supabase";

/** Top-bar account control: "Sign in" when signed out, the Emory email and "Sign out" when signed in. */
export function AuthButton() {
  const router = useRouter();
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    void supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setReady(true);
    });
    const { data } = supabase.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => data.subscription.unsubscribe();
  }, []);

  // Without Supabase the app runs in browser-only demo mode, so there is nothing to sign in to.
  if (!supabase || !ready) return null;

  if (!session) {
    return <Link className="auth-button" href="/login" onClick={event => { if (!captureGuestBeforeLogin()) event.preventDefault(); }}><LogIn size={16} />Sign in</Link>;
  }
  return (
    <div className="auth-status">
      <span className="auth-email" title={session.user.email}>{session.user.email}</span>
      <button className="auth-button" onClick={async () => { await supabase!.auth.signOut(); router.push("/"); }}>
        <LogOut size={16} />Sign out
      </button>
    </div>
  );
}
