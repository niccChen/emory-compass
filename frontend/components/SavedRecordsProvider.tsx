/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { loadSavedRecordIds, SAVED_ITEMS_CHANGED } from "@/lib/saved";
import { supabase } from "@/lib/supabase";

type Snapshot = { owner: string | null | undefined; generation: number; ids: ReadonlySet<string>; ready: boolean; error: boolean };
const initial: Snapshot = { owner: undefined, generation: 0, ids: new Set(), ready: false, error: false };
const SavedRecords = createContext<Snapshot & { markSaved(id: string, generation: number): void; retry(): void }>({ ...initial, markSaved() {}, retry() {} });

export function SavedRecordsProvider({ children }: { children: ReactNode }) {
  const [snapshot, setSnapshot] = useState<Snapshot>(initial);
  const owner = useRef<string | null | undefined>(undefined);
  const generation = useRef(0), revision = useRef(0);
  const refresh = useCallback(async () => {
    const who = owner.current;
    if (who === undefined) return;
    const request = ++revision.current, actor = generation.current;
    setSnapshot(old => ({ ...old, error: false }));
    try {
      const ids = await loadSavedRecordIds(who);
      if (request === revision.current && actor === generation.current)
        setSnapshot({ owner: who, generation: actor, ids, ready: true, error: false });
    } catch {
      // An unreadable status must not masquerade as another account's saved set.
      if (request === revision.current && actor === generation.current)
        setSnapshot(old => ({ ...old, ready: false, error: true }));
    }
  }, []);
  useEffect(() => {
    const switchOwner = (next: string | null) => {
      if (owner.current === next) return;
      owner.current = next; generation.current++; revision.current++;
      setSnapshot({ owner: next, generation: generation.current, ids: new Set(), ready: false, error: false });
      // Leave the auth callback before querying Supabase.
      void Promise.resolve().then(refresh);
    };
    const auth = supabase?.auth.onAuthStateChange((_event, session) => switchOwner(session?.user.id || null));
    if (!supabase) switchOwner(null);
    const changed = () => { void refresh(); };
    const storage = (event: StorageEvent) => { if (!event.key || event.key === "emory-compass-plan" || event.key === SAVED_ITEMS_CHANGED) changed(); };
    const visible = () => { if (document.visibilityState === "visible") changed(); };
    window.addEventListener(SAVED_ITEMS_CHANGED, changed);
    window.addEventListener("storage", storage);
    window.addEventListener("focus", changed);
    window.addEventListener("online", changed);
    document.addEventListener("visibilitychange", visible);
    return () => {
      revision.current++; owner.current = undefined;
      auth?.data.subscription.unsubscribe();
      window.removeEventListener(SAVED_ITEMS_CHANGED, changed);
      window.removeEventListener("storage", storage);
      window.removeEventListener("focus", changed);
      window.removeEventListener("online", changed);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [refresh]);
  const markSaved = useCallback((id: string, actor: number) => {
    if (owner.current === undefined || actor !== generation.current) return;
    revision.current++; // An earlier read cannot undo this successful save.
    setSnapshot(old => ({ ...old, ids: new Set([...old.ids, id]) }));
  }, []);
  return <SavedRecords.Provider value={{ ...snapshot, markSaved, retry: () => { void refresh(); } }}>{children}</SavedRecords.Provider>;
}

export const useSavedRecords = () => useContext(SavedRecords);
