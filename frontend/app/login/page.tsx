/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Bookmark, Check, Compass, GraduationCap, ListTodo, LockKeyhole, Mail } from "lucide-react";
import { captureGuestBeforeLogin, takeImportedConversation } from "@/lib/conversation-history";
import { useGuestConversationImport } from "@/components/GuestConversationImport";
import { supabase } from "@/lib/supabase";
import { importLocalItems } from "@/lib/saved";
import { emptyProfile, requireBasicProfile, SIGNUP_EMAIL_CATEGORIES, type NotificationCategory } from "@/lib/profile";
import { MajorSelect } from "@/components/MajorSelect";
import styles from "./login.module.css";

// Mirrors the database rule in supabase/migrations/20261007000000_emory_email_only.sql.
const EMORY_EMAIL = /^[^@\s]+@emory\.edu$/i;
const MIN_PASSWORD = 8;

export default function LoginPage() {
  const router = useRouter();
  const { run: importBrowserChats } = useGuestConversationImport();
  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [name, setName] = useState("");
  const [major, setMajor] = useState("");
  const [year, setYear] = useState("");
  const [emailChoices, setEmailChoices] = useState<NotificationCategory[]>([]);
  const toggleEmailChoice = (id: NotificationCategory) =>
    setEmailChoices(current => current.includes(id) ? current.filter(value => value !== id) : [...current, id]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(""); setNotice("");
    const form = new FormData(event.currentTarget);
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
    if (!captureGuestBeforeLogin()) { setError("Your browser chat could not be saved. Keep its tab open and try again."); return; }
    setBusy(true);
    try {
      const credentials = { email: email.trim().toLowerCase(), password };
      const profile = mode === "sign-up" ? requireBasicProfile({ ...emptyProfile,
        display_name: name, major, graduation_year: form.get("graduationYear") ? Number(form.get("graduationYear")) : null }) : null;
      const { data, error: authError } = profile
        ? await supabase.auth.signUp({ ...credentials, options: { data: { compass_profile: {
          display_name: profile.display_name, major: profile.major, graduation_year: profile.graduation_year,
          email_categories: emailChoices,
        } } } })
        : await supabase.auth.signInWithPassword(credentials);
      if (authError) throw authError;
      if (mode === "sign-up" && !data.session) {
        setNotice("Check your Emory inbox to confirm your email, then sign in. Your registration details will be restored when you first open My Space.");
        setPassword(""); setMode("sign-in"); return;
      }
      if (!data.session) throw new Error("Sign-in did not complete. Please try again.");
      let planImported = true;
      try { await importLocalItems(data.session.user.id); } catch { planImported = false; /* My Space shows the existing retryable import error. */ }
      try { await importBrowserChats(data.session.user.id); } catch { /* Root notice retains an explicit retry action. */ }
      const importedChat = takeImportedConversation(data.session.user.id);
      router.push(planImported && importedChat ? "/ask" : "/plan");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not connect. Please try again.");
    } finally { setBusy(false); }
  }

  return (
    <div className={styles.page}>
      <aside className={styles.story}><span className={styles.kicker}><Compass size={18} />YOUR NEXT CHAPTER</span><h2>A little direction.<br /><em>A world of possibility.</em></h2><p>Give your academic and career plans a place to grow.</p><ul><li><Bookmark size={18} /><span>Keep opportunities worth exploring.</span></li><li><ListTodo size={18} /><span>Turn a good idea into a next step.</span></li><li><GraduationCap size={18} /><span>Build a workspace that feels like you.</span></li></ul><Link href="/explore">Take a look around<ArrowRight size={15} /></Link><Compass size={210} strokeWidth={.5} className={styles.decor} aria-hidden="true" /></aside>
      <section className={styles.card} aria-labelledby="account-title">
        <div className={styles.modeSwitch} aria-label="Account action"><button type="button" aria-pressed={mode === "sign-in"} disabled={busy} onClick={() => { setMode("sign-in"); setError(""); setNotice(""); }}>Sign in</button><button type="button" aria-pressed={mode === "sign-up"} disabled={busy} onClick={() => { setMode("sign-up"); setError(""); setNotice(""); }}>Create account</button></div>
        <header className={styles.heading}><p className={styles.kicker}>YOUR PERSONAL COMPASS</p><h1 id="account-title">{mode === "sign-in" ? "Welcome back." : "Make yourself at home."}</h1><p>{mode === "sign-in" ? "Sign in to move your browser conversations and saved opportunities into your account." : "Start with a few details. Your opportunities and next steps will all live here."}</p></header>
        {notice && <div className={styles.notice} role="status"><Check size={17} /><p>{notice}</p></div>}
        <form className={styles.form} onSubmit={submit}>
          <fieldset disabled={busy}>
            {mode === "sign-up" && <div className={styles.basics}><h3>A little about you</h3><p>These three details are required. You can update them in My Space.</p><div className={styles.formGrid}>
              <label className={styles.fullWidth}>Your name<input required maxLength={80} autoComplete="name" placeholder="The name you’d like us to use" value={name} onChange={e => setName(e.target.value)} /></label>
              <label>Undergraduate major<MajorSelect required value={major} onChange={setMajor} /></label>
              <label>Expected graduation year<input required name="graduationYear" type="number" min="2000" max="2100" step="1" placeholder="e.g. 2028" value={year} onChange={e => setYear(e.target.value)} /></label>
            </div></div>}
            {mode === "sign-up" && <fieldset className={styles.emailChoices} aria-describedby="email-choices-hint">
              <legend><Mail size={14} />Emails from Compass <span>Optional</span></legend>
              <p id="email-choices-hint">Nothing is emailed unless you pick it. You can change this anytime in My profile.</p>
              <div className={styles.choiceList}>{SIGNUP_EMAIL_CATEGORIES.map(category => <label key={category.id} className={emailChoices.includes(category.id) ? styles.choiceOn : ""}>
                <input type="checkbox" checked={emailChoices.includes(category.id)} onChange={() => toggleEmailChoice(category.id)} />
                <span><strong>{category.label}</strong><small>{category.id === "deadline_reminders" ? "Before your deadlines, at times you can change later." : category.description}</small></span>
              </label>)}</div>
            </fieldset>}
            <div className={styles.credentials}>{mode === "sign-up" && <h3>Your sign-in details</h3>}
              <label>Emory email<input type="email" required autoComplete="email" placeholder="netid@emory.edu" value={email} onChange={event => setEmail(event.target.value)} /></label>
              <label>Password<input type="password" required minLength={mode === "sign-up" ? MIN_PASSWORD : undefined} autoComplete={mode === "sign-in" ? "current-password" : "new-password"} value={password} onChange={event => setPassword(event.target.value)} aria-describedby={mode === "sign-up" ? "password-hint" : undefined} />{mode === "sign-up" && <span id="password-hint" className={styles.hint}>Use at least 8 characters.</span>}</label>
            </div>
            {error && <p className={styles.error} role="alert">{error}</p>}
            <button className={styles.submit} type="submit">{busy ? "Please wait…" : mode === "sign-in" ? "Sign in to My Space" : "Create my account"}<ArrowRight size={16} /></button>
          </fieldset>
        </form>
        <p className={styles.privacy}><LockKeyhole size={13} />Your profile and personal plan are private to your account.</p>
      </section>
    </div>
  );
}
