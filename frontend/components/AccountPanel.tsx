"use client";

import Link from "next/link";
import type { Session } from "@supabase/supabase-js";
import { supabase } from "@/lib/supabase";

/** Account status on My Plan: a link to /login when signed out, the Emory email and sign-out when signed in. */
export function AccountPanel({ session }: { session: Session | null }) {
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
  return (
    <div className="plan-note">
      Items are saved in this browser for now. <Link href="/login">Sign in with your Emory email</Link> to keep your plan across devices;
      anything saved here moves into your account.
    </div>
  );
}
