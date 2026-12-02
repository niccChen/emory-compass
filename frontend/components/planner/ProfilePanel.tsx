/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useState, type FormEvent } from "react";
import { Bell, BellOff, Check, GraduationCap, LockKeyhole, Mail, Save, Send } from "lucide-react";
import { categorySupports, DEFAULT_NOTIFICATION_CATEGORIES, hasBasicProfile, NOTIFICATION_CATEGORIES, requireBasicProfile, sendTestEmail, STANDARD_REMINDER_DAYS, type NotificationCategory, type NotificationChannel, type StudentProfile } from "@/lib/profile";
import styles from "./workspace.module.css";
import { MajorSelect } from "@/components/MajorSelect";
import { MESSAGE_COLUMN_LABELS, saveStatus } from "@/lib/save-status";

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
  const [dirty, setDirty] = useState(false);
  const [justSaved, setJustSaved] = useState(false);
  const initialCustom = profile.reminder_days_before.find(day => !STANDARD_REMINDER_DAYS.includes(day as typeof STANDARD_REMINDER_DAYS[number]));
  const [anotherTime, setAnotherTime] = useState(initialCustom !== undefined);
  const [customDays, setCustomDays] = useState(initialCustom?.toString() || "");
  const onboarding = signedIn && !hasBasicProfile(profile);
  const [testEmail, setTestEmail] = useState<{ busy: boolean; message: string; error: string }>({ busy: false, message: "", error: "" });
  const unsavedMessageSettings = JSON.stringify([draft.notification_channels, draft.notification_categories])
    !== JSON.stringify([profile.notification_channels, profile.notification_categories]);
  const testEmailHint = !signedIn ? "Sign in to use email."
    : !profile.notification_channels.includes("email") ? "Turn on Email reminders above and save your profile first."
    : unsavedMessageSettings ? "Save your profile first so the test uses these settings."
    : `Sends one sample to ${email || "your Emory email"}. Up to one every 10 minutes.`;
  const canSendTest = signedIn && profile.notification_channels.includes("email") && !unsavedMessageSettings && !testEmail.busy;

  async function requestTestEmail() {
    setTestEmail({ busy: true, message: "", error: "" });
    try {
      const to = await sendTestEmail();
      setTestEmail({ busy: false, message: `Test email sent to ${to}. It should arrive within a minute.`, error: "" });
    } catch (err) {
      setTestEmail({ busy: false, message: "", error: err instanceof Error ? err.message : "The test email could not be sent." });
    }
  }

  function toggleChannel(channel: NotificationChannel) {
    setDraft(current => ({ ...current, notification_channels: current.notification_channels.includes(channel)
      ? current.notification_channels.filter(value => value !== channel)
      : [...current.notification_channels, channel] }));
  }

  function toggleReminderDay(day: number) {
    setDraft(current => ({ ...current, reminder_days_before: current.reminder_days_before.includes(day)
      ? current.reminder_days_before.filter(value => value !== day)
      : [...current.reminder_days_before, day] }));
  }

  function categoryValue(category: NotificationCategory, channel: NotificationChannel): boolean {
    return draft.notification_categories?.[category]?.[channel] ?? DEFAULT_NOTIFICATION_CATEGORIES[category][channel] ?? false;
  }

  function toggleCategory(category: NotificationCategory, channel: NotificationChannel) {
    setDraft(current => {
      const settings = { ...DEFAULT_NOTIFICATION_CATEGORIES[category], ...current.notification_categories?.[category] };
      return { ...current, notification_categories: { ...current.notification_categories,
        [category]: { ...settings, [channel]: !(settings[channel] ?? false) } } };
    });
  }

  const channelLabels: Record<NotificationChannel, string> = { in_app: "My Space", email: "Email" };
  function channelHint(channel: NotificationChannel): string {
    if (channel === "email" && !signedIn) return "Sign in to use email";
    if (!draft.notification_channels.includes(channel)) return channel === "email" ? "Turn on Email reminders above" : "Turn on In-site reminders above";
    return "";
  }

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const fixedDays = draft.reminder_days_before.filter(day => STANDARD_REMINDER_DAYS.includes(day as typeof STANDARD_REMINDER_DAYS[number]));
      const customDay = anotherTime ? Number(customDays) : null;
      if (anotherTime && (!Number.isInteger(customDay) || customDay! < 1 || customDay! > 365)) {
        throw new Error("Enter another reminder time between 1 and 365 days before the deadline.");
      }
      const next = { ...draft, graduation_year: year ? Number(year) : null,
        research_interests: research.split(",").map(value => value.trim()).filter(Boolean),
        career_interests: career.split(",").map(value => value.trim()).filter(Boolean),
        reminder_days_before: customDay === null ? fixedDays : [...fixedDays, customDay] };
      await onSave(signedIn ? requireBasicProfile(next) : next);
      setMessage(signedIn ? "Your profile is saved to your account." : "Your profile is saved in this browser.");
      setDirty(false); setJustSaved(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save your profile."); }
    finally { setBusy(false); }
  }

  const status = saveStatus({ dirty, busy, justSaved });

  return <section className={styles.panel} aria-labelledby="profile-title">
    <div className={styles.panelHeading}><div><p className={styles.kicker}>A little about you</p><h2 id="profile-title">My profile</h2></div><GraduationCap size={25} /></div>
    <p className={styles.description}>{signedIn ? "Start with your name, major, and expected graduation year. Research and career interests are optional." : "Keep your academic interests and next chapter in one place. All fields are optional in browser mode."}</p>
    <form className={styles.profileForm} onSubmit={submit} onChange={() => { setMessage(""); setError(""); setDirty(true); setJustSaved(false); }}>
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
          <fieldset className={styles.reminderTiming} disabled={!draft.notification_channels.length}>
            <legend>When should we remind you?</legend>
            <p>Select as many times as you need. These settings apply to every deadline in My Space.</p>
            <div className={styles.timingGrid}>
              {STANDARD_REMINDER_DAYS.map(day => <label key={day} className={draft.reminder_days_before.includes(day) ? styles.channelSelected : ""}>
                <input type="checkbox" checked={draft.reminder_days_before.includes(day)} onChange={() => toggleReminderDay(day)} />
                <span><strong>{day === 30 ? "1 month before" : day === 14 ? "2 weeks before" : day === 7 ? "1 week before" : `${day} day${day === 1 ? "" : "s"} before`}</strong>{day === 30 && <small>Calculated as 30 days.</small>}</span>
              </label>)}
              <label className={anotherTime ? styles.channelSelected : ""}>
                <input type="checkbox" checked={anotherTime} onChange={e => { setAnotherTime(e.target.checked); if (!e.target.checked) setCustomDays(""); }} />
                <span><strong>Another time</strong><small>Choose a different number of days.</small></span>
              </label>
            </div>
            {anotherTime && <label className={styles.customTiming}>Remind me
              <span><input type="number" min="1" max="365" step="1" required value={customDays} onChange={e => setCustomDays(e.target.value)} />days before</span>
            </label>}
            {!draft.notification_channels.length && <span className={styles.fieldHint}>Choose a reminder method above to use these times.</span>}
          </fieldset>
          <fieldset className={styles.messageCenter} id="message-center" disabled={!draft.notification_channels.length}>
            <legend>Message center</legend>
            <p>Turn each kind of message on or off for My Space and for email. A column only works when that reminder method is selected above.</p>
            <div className={styles.messageTable} role="table" aria-label="Message settings by type">
              <div className={styles.messageHeader} role="row"><span role="columnheader">Message</span>{(["in_app", "email"] as const).map(channel => <span role="columnheader" key={channel}>{MESSAGE_COLUMN_LABELS[channel]}{channelHint(channel) && <small>{channelHint(channel)}</small>}</span>)}</div>
              {NOTIFICATION_CATEGORIES.map(category => <div className={styles.messageRow} role="row" key={category.id}>
                <span role="cell"><strong>{category.label}</strong><small>{category.description}</small></span>
                {(["in_app", "email"] as const).map(channel => {
                  if (!categorySupports(category.id, channel)) return <span role="cell" key={channel} className={styles.notApplicable}>{channel === "in_app" ? "Shown on Overview" : "Not available"}</span>;
                  const unavailable = Boolean(channelHint(channel));
                  const on = categoryValue(category.id, channel);
                  return <span role="cell" key={channel}><label className={[styles.switch, on && !unavailable ? styles.switchOn : "", unavailable ? styles.switchMuted : ""].filter(Boolean).join(" ")}>
                    <input type="checkbox" role="switch" checked={on} disabled={unavailable} aria-label={`${category.label} by ${channelLabels[channel].toLowerCase()}`} onChange={() => toggleCategory(category.id, channel)} />
                    <span aria-hidden="true" /><b>{unavailable ? "Off" : on ? "On" : "Off"}</b>
                  </label></span>;
                })}
              </div>)}
            </div>
            <div className={styles.testEmailRow}>
              <span><strong>See what our emails look like</strong><small id="test-email-hint">{testEmailHint}</small></span>
              <button type="button" className={styles.outlineButton} disabled={!canSendTest} aria-describedby="test-email-hint" onClick={() => void requestTestEmail()}>
                <Send size={14} />{testEmail.busy ? "Sending…" : "Send me a test email"}
              </button>
            </div>
            {testEmail.message && <p className={styles.success} role="status"><Check size={16} />{testEmail.message}</p>}
            {testEmail.error && <p className={styles.error} role="alert">{testEmail.error}</p>}
          </fieldset>
        </fieldset>
        <div className={[styles.formFooter, styles.saveBar, status.tone === "unsaved" ? styles.saveBarUnsaved : ""].filter(Boolean).join(" ")}>
          <span className={styles.privacy}><LockKeyhole size={14} />{signedIn ? "Private to your account" : "Stored in this browser"}{email && <span> · {email}</span>}</span>
          <span className={styles.saveActions}>
            {status.text && <span className={[styles.saveStatus, styles[`saveStatus_${status.tone}`]].join(" ")} role="status" aria-live="polite">{status.tone === "saved" && <Check size={14} />}{status.text}</span>}
            <button className={styles.primaryButton} type="submit"><Save size={15} />{busy ? "Saving…" : onboarding ? "Save and continue" : "Save profile"}</button>
          </span>
        </div>
      </fieldset>
      {message && <p className={styles.success} role="status"><Check size={16} />{message}</p>}
      {error && <p className={styles.error} role="alert">{error}</p>}
    </form>
  </section>;
}
