"use client";

import { useState, type FormEvent } from "react";
import { Bell, BellOff, Check, GraduationCap, LockKeyhole, Mail, Save } from "lucide-react";
import { hasBasicProfile, requireBasicProfile, type NotificationChannel, type StudentProfile } from "@/lib/profile";
import styles from "./workspace.module.css";
import { MajorSelect } from "@/components/MajorSelect";

export function ProfilePanel({ profile, email, signedIn, onSave }: {
  profile: StudentProfile; email?: string; signedIn: boolean;
  onSave: (profile: StudentProfile) => Promise<void>;
}) {
  const [draft, setDraft] = useState(profile);
  const [research, setResearch] = useState(profile.research_interests.join(", "));
  const [career, setCareer] = useState(profile.career_interests.join(", "));
  const [year, setYear] = useState(profile.graduation_year?.toString() || "");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const onboarding = signedIn && !hasBasicProfile(profile);

  function toggleChannel(channel: NotificationChannel) {
    setDraft(current => ({ ...current, notification_channels: current.notification_channels.includes(channel)
      ? current.notification_channels.filter(value => value !== channel)
      : [...current.notification_channels, channel] }));
  }

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const next = { ...draft, graduation_year: year ? Number(year) : null,
        research_interests: research.split(",").map(value => value.trim()).filter(Boolean),
        career_interests: career.split(",").map(value => value.trim()).filter(Boolean) };
      await onSave(signedIn ? requireBasicProfile(next) : next);
      setMessage(signedIn ? "Your profile is saved to your account." : "Your profile is saved in this browser.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save your profile."); }
    finally { setBusy(false); }
  }

  return <section className={styles.panel} aria-labelledby="profile-title">
    <div className={styles.panelHeading}><div><p className={styles.kicker}>A little about you</p><h2 id="profile-title">My profile</h2></div><GraduationCap size={25} /></div>
    <p className={styles.description}>{signedIn ? "Start with your name, major, and expected graduation year. Research and career interests are optional." : "Keep your academic interests and next chapter in one place. All fields are optional in browser mode."}</p>
    <form className={styles.profileForm} onSubmit={submit} onChange={() => { setMessage(""); setError(""); }}>
      <fieldset disabled={busy}>
        <div className={styles.formGrid}>
          <label>Your name<input required={signedIn} autoComplete="name" maxLength={80} placeholder="What should we call you?" value={draft.display_name} onChange={e => setDraft({ ...draft, display_name: e.target.value })} /></label>
          <label>Graduation year<input required={signedIn} type="number" min="2000" max="2100" step="1" placeholder="e.g. 2028" value={year} onChange={e => setYear(e.target.value)} /></label>
          <label className={styles.fullWidth}>Undergraduate major<MajorSelect required={signedIn} value={draft.major} onChange={major => setDraft({ ...draft, major })} /></label>
          <label className={styles.fullWidth}>Research interests<input value={research} placeholder="e.g. natural language processing, public health" onChange={e => setResearch(e.target.value)} aria-describedby="research-hint" /><span id="research-hint" className={styles.fieldHint}>Separate interests with commas. Up to 12 interests.</span></label>
          <label className={styles.fullWidth}>Career interests<input value={career} placeholder="e.g. software engineering, medicine" onChange={e => setCareer(e.target.value)} aria-describedby="career-hint" /><span id="career-hint" className={styles.fieldHint}>These are your personal notes; they do not change search results.</span></label>
        </div>
        <fieldset className={styles.reminderPreferences}>
          <legend>Reminder preferences</legend>
          <p>Choose one or more reminder methods, or select No reminders to turn them off.</p>
          <div className={styles.channelGrid}>
            <label className={draft.notification_channels.includes("in_app") ? styles.channelSelected : ""}>
              <input type="checkbox" checked={draft.notification_channels.includes("in_app")} onChange={() => toggleChannel("in_app")} />
              <span className={styles.channelIcon}><Bell size={18} /></span>
              <span><strong>In-site reminders</strong><small>See reminders when you open My Space.</small></span>
            </label>
            <label className={[draft.notification_channels.includes("email") ? styles.channelSelected : "", !signedIn ? styles.channelDisabled : ""].filter(Boolean).join(" ")}>
              <input type="checkbox" disabled={!signedIn} checked={draft.notification_channels.includes("email")} onChange={() => toggleChannel("email")} />
              <span className={styles.channelIcon}><Mail size={18} /></span>
              <span><strong>Email reminders</strong><small>{signedIn ? "Receive reminders at your Emory email." : "Sign in to use your Emory email."}</small></span>
            </label>
            <label className={!draft.notification_channels.length ? styles.channelSelected : ""}>
              <input type="checkbox" checked={!draft.notification_channels.length} onChange={() => setDraft(current => ({ ...current, notification_channels: [] }))} />
              <span className={styles.channelIcon}><BellOff size={18} /></span>
              <span><strong>No reminders</strong><small>Turn off all deadline reminders.</small></span>
            </label>
          </div>
        </fieldset>
        <div className={styles.formFooter}><span className={styles.privacy}><LockKeyhole size={14} />{signedIn ? "Private to your account" : "Stored in this browser"}{email && <span> · {email}</span>}</span><button className={styles.primaryButton} type="submit"><Save size={15} />{busy ? "Saving…" : onboarding ? "Save and continue" : "Save profile"}</button></div>
      </fieldset>
      {message && <p className={styles.success} role="status"><Check size={16} />{message}</p>}
      {error && <p className={styles.error} role="alert">{error}</p>}
    </form>
  </section>;
}
