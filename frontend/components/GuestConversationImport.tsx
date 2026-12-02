/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { supabase } from "@/lib/supabase";
import { importGuestHistory } from "@/lib/conversation-history";

type Notice = { busy: boolean; count: number; error: string };
const Context = createContext<{ notice: Notice; run(owner: string, onlyClaimed?: boolean): Promise<void>; retry(): void }>({
  notice: { busy: false, count: 0, error: "" }, async run() {}, retry() {},
});
export function GuestConversationImportProvider({ children }: { children: ReactNode }) {
  const [notice, setNotice] = useState<Notice>({ busy: false, count: 0, error: "" });
  const current = useRef<string | null | undefined>(undefined), epoch = useRef(0);
  const run = useCallback(async (owner: string, onlyClaimed = false) => {
    if (current.current !== owner) throw new Error("Your account changed.");
    const stamp = epoch.current;
    setNotice(old => ({ busy: true, count: old.count, error: "" }));
    try {
      const result = await importGuestHistory(owner, onlyClaimed);
      if (stamp === epoch.current) setNotice(old => ({ busy: false, count: result.count || old.count, error: "" }));
    } catch (error) {
      if (stamp === epoch.current) setNotice({ busy: false, count: 0,
        error: error instanceof Error ? error.message : "Browser conversations could not be moved. Please retry." });
      throw error;
    }
  }, []);
  useEffect(() => {
    const timers = new Set<ReturnType<typeof setTimeout>>();
    const listener = supabase?.auth.onAuthStateChange((event, session) => {
      const next = session?.user.id || null;
      if (next === current.current) return;
      const previous = current.current;
      current.current = next; epoch.current++; setNotice({ busy: false, count: 0, error: "" });
      if (!next) return;
      const stamp = epoch.current;
      const full = previous === null || event === "SIGNED_IN";
      const timer = setTimeout(() => {
        timers.delete(timer);
        if (stamp === epoch.current) void run(next, !full).catch(() => undefined);
      }, 0);
      timers.add(timer);
    });
    return () => { epoch.current++; current.current = undefined; timers.forEach(clearTimeout); listener?.data.subscription.unsubscribe(); };
  }, [run]);
  return <Context.Provider value={{ notice, run, retry() { if (current.current) void run(current.current, true).catch(() => undefined); } }}>{children}</Context.Provider>;
}
export const useGuestConversationImport = () => useContext(Context);
export function GuestConversationImportNotice() {
  const { notice, retry } = useGuestConversationImport();
  if (!notice.busy && !notice.error && !notice.count) return null;
  return <div className={notice.error ? "error-box" : "search-note"} role={notice.error ? "alert" : "status"}>
    {notice.busy ? "Saving your browser conversations to your account…" : notice.error
      ? <>{notice.error} <button type="button" onClick={retry}>Retry chat import</button></>
      : <>{notice.count} browser conversation{notice.count === 1 ? " is" : "s are"} now saved to your account. <a href="/ask">Continue chatting</a></>}
  </div>;
}
