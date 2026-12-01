/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import Link from "next/link";
import type { Session } from "@supabase/supabase-js";
import { supabaseConfigured } from "@/lib/supabase";

/** Account note on My Plan: a link to /login when signed out, a short confirmation when signed in. */
export function AccountPanel({ session }: { session: Session | null }) {
  if (!supabaseConfigured) {
    return <div className="plan-note">Demo mode stores items in this browser. Configure Supabase to sign in and sync across devices.</div>;
  }
  if (session) {
    // The top bar already shows the email and Sign out.
    return <div className="plan-note">Your plan is saved to your account.</div>;
  }
  return (
    <div className="plan-note">
      Items are saved in this browser for now. <Link href="/login">Sign in with your Emory email</Link> to keep your plan across devices;
      anything saved here moves into your account.
    </div>
  );
}
