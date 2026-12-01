import { createClient, type SupabaseClient } from "@supabase/supabase-js";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const supabaseConfigured = Boolean(url && publishableKey);

// Null when Supabase is not configured; the app then falls back to browser-local demo mode.
export const supabase: SupabaseClient | null =
  typeof window !== "undefined" && url && publishableKey ? createClient(url, publishableKey) : null;
