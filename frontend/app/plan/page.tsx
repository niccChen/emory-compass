/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, ArrowUpRight, Bell, Bookmark, BookmarkPlus, CalendarClock, CalendarDays, Check, CheckCheck, ChevronRight, CircleUserRound, Compass, GraduationCap, LayoutDashboard, ListTodo, LockKeyhole, Plus, Sparkles, X } from "lucide-react";
import type { Session } from "@supabase/supabase-js";
import { ProfilePanel } from "@/components/planner/ProfilePanel";
import { SavedBoard, type ExternalInput, type SavedPatch } from "@/components/planner/SavedBoard";
import { pastEvents } from "@/lib/past-events";
import { TaskBoard, TaskList, type TaskPatch } from "@/components/planner/TaskBoard";
import { acknowledgeEventChange, addExternalOpportunity, currentUserId, importLocalItems, loadSavedItems, removeSavedItem, saveRecord, updateSavedItem } from "@/lib/saved";
import { addTask, loadTasks, removeTask, updateTask } from "@/lib/tasks";
import { emptyProfile, hasBasicProfile, loadStudentProfile, notificationEnabled, profileProgress, requireBasicProfile, saveStudentProfile, type StudentProfile } from "@/lib/profile";
import { eventChanges, formatEventTime, newMatches, type EventChange } from "@/lib/notifications";
import { getCatalog } from "@/lib/api";
import { daysUntil, deadlineLabel, emoryDateKey, planSummary, reminderDeadlines, sortTasks } from "@/lib/planner";
import { loadReadReminderKeys, markRemindersRead, reminderOccurrenceKey } from "@/lib/reminders";
import { supabase, supabaseConfigured } from "@/lib/supabase";
import type { OpportunityRecord, PlanTask, SavedItem } from "@/lib/types";
import styles from "@/components/planner/workspace.module.css";

type Section = "overview" | "tasks" | "saved" | "profile";

export default function PlanPage() {
  const [section, setSection] = useState<Section>("overview");
  const [taskView, setTaskView] = useState<"open" | "completed">("open");
  const [items, setItems] = useState<SavedItem[]>([]), [tasks, setTasks] = useState<PlanTask[]>([]);
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<StudentProfile>({ ...emptyProfile });
  const [profileReady, setProfileReady] = useState(false), [planReady, setPlanReady] = useState(false);
  const [profileError, setProfileError] = useState(""), [error, setError] = useState("");
  const [loading, setLoading] = useState(true), [adding, setAdding] = useState(false);
  const [now, setNow] = useState<Date | null>(null);
  const accountEpoch = useRef(0);
  const [profileVersion, setProfileVersion] = useState(0);
  const [readReminderKeys, setReadReminderKeys] = useState<Set<string>>(new Set());
  const [reminderStatusReady, setReminderStatusReady] = useState(false), [updatingReminders, setUpdatingReminders] = useState(false);
  const [catalog, setCatalog] = useState<OpportunityRecord[] | null>(null);
  const [noticeBusy, setNoticeBusy] = useState("");

  // Deep links from emails: /plan?section=profile opens the message center.
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("section");
    if (requested === "profile" || requested === "tasks" || requested === "saved") setSection(requested);
  }, []);

  // The catalog powers "New for you" and "Event updates". Expired records are included
  // so an event that simply ended is not mistaken for one that was removed.
  useEffect(() => {
    let stopped = false;
    getCatalog({ includeExpired: true }).then(records => { if (!stopped) setCatalog(records); }).catch(() => { if (!stopped) setCatalog(null); });
    return () => { stopped = true; };
  }, []);

  useEffect(() => {
    setNow(new Date());
    const timer = window.setInterval(() => setNow(new Date()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  const refresh = useCallback(async () => {
    const epoch = accountEpoch.current;
    const [saved, steps] = await Promise.all([loadSavedItems(), loadTasks()]);
    if (epoch !== accountEpoch.current) return;
    setItems(saved); setTasks(steps); setPlanReady(true); setError("");
  }, []);

  const refreshProfile = useCallback(async (owner: string | null) => {
    const epoch = accountEpoch.current;
    const next = await loadStudentProfile(owner);
    if (epoch !== accountEpoch.current) return;
    setProfile(next); setProfileReady(true); setProfileError(""); setProfileVersion(value => value + 1);
    if (owner && !hasBasicProfile(next)) setSection("profile");
  }, []);

  useEffect(() => {
    let stopped = false;
    let lastUser: string | null | undefined;
    const pending = new Set<ReturnType<typeof setTimeout>>();
    function activate(next: Session | null) {
      const owner = next?.user.id || null;
      if (stopped || owner === lastUser) return;
      lastUser = owner;
      const epoch = ++accountEpoch.current;
      setSession(next); setItems([]); setTasks([]); setProfile({ ...emptyProfile }); setReadReminderKeys(new Set());
      setLoading(true); setPlanReady(false); setProfileReady(false); setError(""); setProfileError(""); setAdding(false);
      setReminderStatusReady(false); setUpdatingReminders(false);
      // Run storage calls after the auth notification has released its lock.
      const timer = setTimeout(() => {
        pending.delete(timer);
        if (stopped || epoch !== accountEpoch.current) return;
        const plan = async () => {
          let importError = "";
          if (owner) {
            try { await importLocalItems(); }
            catch (err) { importError = err instanceof Error ? err.message : "Could not import your browser plan."; }
          }
          if (stopped || epoch !== accountEpoch.current) return;
          try {
            await refresh();
            if (importError && epoch === accountEpoch.current) setError(importError);
          } catch (err) {
            if (epoch === accountEpoch.current) setError(err instanceof Error ? err.message : "Could not load your plan.");
          }
        };
        const personal = refreshProfile(owner).catch(err => {
          if (!stopped && epoch === accountEpoch.current) setProfileError(err instanceof Error ? err.message : "Could not load your profile.");
        });
        void Promise.all([plan(), personal]).finally(() => { if (!stopped && epoch === accountEpoch.current) setLoading(false); });
      }, 0);
      pending.add(timer);
    }
    if (!supabase) activate(null);
    const subscription = supabase?.auth.onAuthStateChange((_event, next) => activate(next));
    return () => { stopped = true; accountEpoch.current++; pending.forEach(clearTimeout); subscription?.data.subscription.unsubscribe(); };
  }, [refresh, refreshProfile]);

  async function mutate(action: () => Promise<unknown>) {
    const epoch = accountEpoch.current;
    const owner = session?.user.id || null;
    if (loading || !planReady || await currentUserId() !== owner || epoch !== accountEpoch.current) {
      throw new Error("Your workspace changed. Please wait for it to load and try again.");
    }
    await action();
    if (epoch !== accountEpoch.current) throw new Error("Your account changed. Open your current plan to continue.");
    await refresh();
  }

  const changeTask = (id: string, patch: TaskPatch) => mutate(() => updateTask(id, patch));
  const deleteTask = (id: string) => mutate(() => removeTask(id));
  const createTask = (item: SavedItem, title: string, due: string) => mutate(() => addTask(item, title, due));
  const createExternal = (input: ExternalInput) => mutate(() => addExternalOpportunity(input));
  const changeSaved = (item: SavedItem, patch: SavedPatch) => mutate(() => updateSavedItem(item.id, patch, item.itemType));
  const deleteSaved = (item: SavedItem) => mutate(() => removeSavedItem(item.id, item.itemType));

  async function saveProfile(next: StudentProfile) {
    const epoch = accountEpoch.current;
    if (!profileReady || loading) throw new Error("Wait for your profile to load before saving.");
    const wasOnboarding = Boolean(session) && !hasBasicProfile(profile);
    const saved = await saveStudentProfile(session ? requireBasicProfile(next) : next, session?.user.id || null);
    if (epoch !== accountEpoch.current) throw new Error("Your account changed. Please reopen your profile.");
    setProfile(saved);
    if (wasOnboarding) setSection("overview");
  }

  const today = now ? emoryDateKey(now) : "";
  const summary = planSummary(items, tasks, today);
  const openTasks = sortTasks(tasks.filter(task => !task.completed && items.some(item => item.id === task.itemId)));
  const progress = profileProgress(profile);
  const name = profile.display_name.trim();
  const initials = name ? name.split(/\s+/).slice(0, 2).map(part => part[0]).join("").toUpperCase() : "";
  const accountKey = session?.user.id || "browser";
  const navigation: Array<{ id: Section; label: string; icon: typeof Compass; count?: number }> = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "tasks", label: "My tasks", icon: ListTodo, count: summary.openTasks },
    { id: "saved", label: "Saved opportunities", icon: Bookmark, count: items.length },
    { id: "profile", label: "My profile", icon: CircleUserRound },
  ];
  const stats = [
    { label: "Saved opportunities", value: summary.saved, note: "Possibilities to explore", icon: Bookmark, target: "saved" as Section, color: styles.statBlue },
    { label: "Tasks to do", value: summary.openTasks, note: summary.overdue ? `${summary.overdue} overdue deadline${summary.overdue === 1 ? "" : "s"} in your plan` : "One step at a time", icon: ListTodo, target: "tasks" as Section, color: styles.statGold },
    { label: "Due in 7 days", value: summary.dueSoon, note: "Today through the next 6 days", icon: CalendarDays, target: "overview" as Section, color: styles.statRose },
    { label: "Tasks completed", value: summary.completedTasks, note: "A little progress adds up", icon: CheckCheck, target: "tasks" as Section, color: styles.statGreen },
  ];
  const showLeadTime = notificationEnabled(profile, "deadline_reminders", "in_app");
  const showOverdue = notificationEnabled(profile, "overdue_alerts", "in_app");
  const activeReminders = reminderDeadlines(summary.deadlines, today, profile.reminder_days_before)
    .filter(deadline => daysUntil(deadline.date, today) < 0 ? showOverdue : showLeadTime);
  const past = now ? pastEvents(items, catalog, now) : new Map<string, string>();
  const matches = catalog && today && notificationEnabled(profile, "new_matches", "in_app") ? newMatches(catalog, profile, items, today) : [];
  const changes = catalog && notificationEnabled(profile, "event_changes", "in_app") ? eventChanges(items, catalog) : [];

  async function saveMatch(record: OpportunityRecord) {
    setNoticeBusy(record.id);
    try { await mutate(() => saveRecord(record, session?.user.id || null)); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not save this opportunity."); }
    finally { setNoticeBusy(""); }
  }

  async function acknowledge(change: EventChange) {
    setNoticeBusy(change.item.id);
    try { await mutate(() => acknowledgeEventChange(change.item, change.record)); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update this event."); }
    finally { setNoticeBusy(""); }
  }
  const unreadReminders = activeReminders.filter(deadline => !readReminderKeys.has(reminderOccurrenceKey(deadline, today)));
  const overdueReminders = unreadReminders.filter(deadline => daysUntil(deadline.date, today) < 0).length;
  const upcomingReminders = unreadReminders.length - overdueReminders;

  useEffect(() => {
    if (!today || loading) return;
    const epoch = accountEpoch.current;
    const owner = session?.user.id || null;
    setReminderStatusReady(false);
    void loadReadReminderKeys(owner, today).then(keys => {
      if (epoch === accountEpoch.current) setReadReminderKeys(keys);
    }).catch(err => {
      if (epoch === accountEpoch.current) setError(err instanceof Error ? err.message : "Could not load reminder status.");
    }).finally(() => { if (epoch === accountEpoch.current) setReminderStatusReady(true); });
  }, [today, loading, session?.user.id]);

  async function dismissReminders(deadlines: typeof activeReminders) {
    if (!deadlines.length || updatingReminders) return;
    const epoch = accountEpoch.current;
    const owner = session?.user.id || null;
    setUpdatingReminders(true);
    try {
      const keys = await markRemindersRead(deadlines, today, owner);
      if (epoch !== accountEpoch.current) return;
      setReadReminderKeys(current => new Set([...current, ...keys]));
    } catch (err) {
      if (epoch === accountEpoch.current) setError(err instanceof Error ? err.message : "Could not update reminder status.");
    } finally { if (epoch === accountEpoch.current) setUpdatingReminders(false); }
  }

  return <div className={styles.workspace}>
    <aside className={styles.sidebar} aria-label="Personal workspace">
      <Link href="/plan" className={styles.workspaceBrand}><Compass size={19} />MY COMPASS</Link>
      <div className={styles.studentCard}><div className={styles.avatar}>{initials || <GraduationCap size={27} />}</div><strong>{loading ? "Your workspace" : name || "Your next chapter"}</strong><span>{profile.major || "A little direction goes a long way."}</span>{profile.graduation_year && <small>Class of {profile.graduation_year}</small>}<span className={styles.storagePill}>{session ? <><LockKeyhole size={11} />Account workspace</> : "Browser workspace"}</span></div>
      <nav className={styles.workspaceNav} aria-label="My Space">{navigation.map(({ id, label, icon: Icon, count }) => <button key={id} aria-current={section === id ? "page" : undefined} onClick={() => setSection(id)}><Icon size={18} /><span>{label}</span>{count !== undefined && <small>{loading ? "–" : count}</small>}</button>)}</nav>
      <div className={styles.sidebarBottom}><span className={styles.sidebarSpark}><Sparkles size={20} /></span><h3>A starting point, whenever you need one.</h3><p>Find people and possibilities with a little help from Compass.</p><Link href="/ask">Ask Compass<ArrowUpRight size={15} /></Link></div>
      <span className={styles.sidebarFootnote}><LockKeyhole size={12} />{session ? "Your space. Your pace." : "Your plan stays in this browser."}</span>
    </aside>
    <div className={styles.main}>
      <header className={styles.header}>
        <div className={styles.headerOverline}><span>MY SPACE</span><span className={styles.date}>{now && new Intl.DateTimeFormat("en-US", { weekday: "long", month: "long", day: "numeric", timeZone: "America/New_York" }).format(now)}</span></div>
        <div className={styles.welcomeRow}><div><h1>{section === "overview" ? name ? `Welcome back, ${name.split(/\s+/)[0]}.` : "A plan for what’s next." : section === "tasks" ? "Turn intentions into action." : section === "saved" ? "Possibilities worth keeping." : "Make this space yours."}</h1><p>{section === "overview" ? "Your opportunities, next steps, and a little room to grow." : section === "tasks" ? "A clear view of what to do next, all in one place." : section === "saved" ? "Keep track of the people and opportunities that inspire you." : "Tell your story. Start with what interests you."}</p></div><Link className={styles.outlineButton} href="/explore">Find opportunities<ArrowUpRight size={15} /></Link></div>
      </header>
      {!session && <div className={styles.guestNote}><span><LockKeyhole size={14} />{supabaseConfigured ? "You’re using a browser-only workspace." : "Preview mode · Your changes are saved in this browser."}</span>{supabaseConfigured ? <Link href="/login">Sign in to sync your plan<ArrowRight size={14} /></Link> : <span>Your personal workspace, ready to explore.</span>}</div>}
      {session && <div className={styles.accountNote}><Check size={13} />Saved to your account<span>{session.user.email}</span></div>}
      {!loading && session && profileReady && !hasBasicProfile(profile) && <div className={styles.setupNote}><GraduationCap size={21} /><div><strong>Let’s make this space yours.</strong><p>Add your name, major, and graduation year to finish setting up your profile.</p></div>{section !== "profile" && <button className={styles.textButton} onClick={() => setSection("profile")}>Complete my profile<ArrowRight size={14} /></button>}</div>}
      {!loading && profileReady && reminderStatusReady && section === "overview" && unreadReminders.length > 0 &&
        <div className={styles.reminderBanner} role="status"><Bell size={18} /><div className={styles.reminderContent}><div className={styles.reminderHeading}><div><strong>Deadline reminder</strong><p>{overdueReminders > 0 ? `${overdueReminders} overdue` : ""}{overdueReminders > 0 && upcomingReminders > 0 ? " · " : ""}{upcomingReminders > 0 ? `${upcomingReminders} reached your selected reminder time today` : ""}</p></div><button className={styles.textButton} disabled={updatingReminders} onClick={() => void dismissReminders(unreadReminders)}><X size={13} />Dismiss all</button></div><ul className={styles.reminderList}>{unreadReminders.slice(0, 3).map(deadline => <li key={reminderOccurrenceKey(deadline, today)}><span><b>{deadline.title}</b><small>{deadlineLabel(deadline.date, today)} · {deadline.context}</small></span><button disabled={updatingReminders} onClick={() => void dismissReminders([deadline])}>Mark as read</button></li>)}</ul>{unreadReminders.length > 3 && <small className={styles.moreReminders}>+{unreadReminders.length - 3} more reminder{unreadReminders.length === 4 ? "" : "s"}</small>}</div><button className={styles.textButton} onClick={() => document.getElementById("deadline-title")?.scrollIntoView({ block: "center" })}>View deadlines<ArrowRight size={14} /></button></div>}
      {error && <div className={styles.errorBanner} role="alert">{error}<button className={styles.textButton} onClick={() => void refresh().catch(err => setError(err.message))}>Retry loading plan</button></div>}
      {loading ? <div className={styles.loading} role="status"><Compass size={30} /><p>Getting your workspace ready…</p></div> : <div key={accountKey}>
        {section === "overview" && <>
          <section className={styles.stats} aria-label="Plan overview">{stats.map(({ label, value, note, icon: Icon, target, color }) => <button className={styles.stat} key={label} onClick={() => { setTaskView(label === "Tasks completed" ? "completed" : "open"); setSection(target); if (label === "Due in 7 days") document.getElementById("deadline-title")?.scrollIntoView({ block: "center" }); }}><div className={styles.statTop}><span className={`${styles.statIcon} ${color}`}><Icon size={18} /></span><ArrowUpRight size={14} /></div><strong>{planReady ? value.toString().padStart(2, "0") : "–"}</strong><span className={styles.statLabel}>{label}</span><small>{note}</small></button>)}</section>
          {(changes.length > 0 || matches.length > 0) && <div className={styles.noticeGrid}>
            {changes.length > 0 && <section className={`${styles.panel} ${styles.noticePanel}`} aria-labelledby="event-updates-title">
              <div className={styles.panelHeading}><div><p className={styles.kicker}>Please double-check</p><h2 id="event-updates-title">Event updates</h2></div><CalendarClock size={20} /></div>
              <ul className={styles.noticeList}>{changes.map(change => <li key={change.item.id}>
                <div><b>{change.item.title}</b>
                  {change.changes.includes("removed") ? <small>No longer listed in the Compass catalog. Check the official page before you go.</small>
                    : <small>{change.changes.includes("time") && <>Time: <s>{formatEventTime(change.item.eventSnapshot?.event_start)}</s> → {formatEventTime(change.record?.event_start)}</>}{change.changes.length > 1 && <br />}{change.changes.includes("location") && <>Place: <s>{change.item.eventSnapshot?.location || "Not listed"}</s> → {change.record?.location || "Not listed"}</>}</small>}
                </div>
                <span className={styles.noticeActions}>{change.record && <a href={change.record.registration_url || change.record.source_url} target="_blank" rel="noreferrer">Official page<ArrowUpRight size={12} /></a>}<button disabled={noticeBusy === change.item.id} onClick={() => void acknowledge(change)}>Got it</button></span>
              </li>)}</ul>
            </section>}
            {matches.length > 0 && <section className={`${styles.panel} ${styles.noticePanel}`} aria-labelledby="new-matches-title">
              <div className={styles.panelHeading}><div><p className={styles.kicker}>Recently added</p><h2 id="new-matches-title">New for you</h2></div><Sparkles size={20} /></div>
              <ul className={styles.noticeList}>{matches.slice(0, 4).map(({ record, term }) => <li key={record.id}>
                <div><b>{record.title}</b><small>{record.event_start ? `${formatEventTime(record.event_start)} · ` : ""}{record.department || record.organization} · matches “{term}”</small></div>
                <span className={styles.noticeActions}><a href={record.registration_url || record.profile_url || record.source_url} target="_blank" rel="noreferrer">Source<ArrowUpRight size={12} /></a><button disabled={noticeBusy === record.id} onClick={() => void saveMatch(record)}><BookmarkPlus size={12} />Save</button></span>
              </li>)}</ul>
              {matches.length > 4 && <small className={styles.moreReminders}>+{matches.length - 4} more</small>}
              <p className={styles.deadlineHint}>Based on your major and interests in My profile.</p>
            </section>}
          </div>}
          <div className={styles.overviewGrid}>
            <section className={`${styles.panel} ${styles.nextSteps}`} aria-labelledby="next-title"><div className={styles.panelHeading}><div><p className={styles.kicker}>A little progress today</p><h2 id="next-title">Your next steps</h2></div><button className={styles.textButton} onClick={() => setSection("tasks")}>View all<ArrowRight size={14} /></button></div>
              {openTasks.length ? <TaskList tasks={openTasks.slice(0, 4)} items={items} today={today} onUpdate={changeTask} onRemove={deleteTask} /> : <div className={styles.empty}><span className={styles.emptyIcon}><ListTodo size={28} /></span><h3>{summary.completedTasks ? "A little breathing room." : "Big plans start small."}</h3><p>{summary.completedTasks ? "Your tasks are complete. Add your next step when you’re ready." : "Add a next step to a saved opportunity. We’ll keep it all together here."}</p><button className={styles.outlineButton} onClick={() => setSection(items.length ? "tasks" : "saved")}><Plus size={15} />{items.length ? "Plan a next step" : "Start your plan"}</button></div>}
            </section>
            <section className={`${styles.panel} ${styles.deadlinePanel}`} aria-labelledby="deadline-title"><div className={styles.panelHeading}><div><p className={styles.kicker}>Keep an eye on</p><h2 id="deadline-title">On the horizon</h2></div><CalendarDays size={20} /></div>
              {summary.deadlines.length ? <ul className={styles.deadlineList}>{summary.deadlines.slice(0, 4).map(deadline => <li key={`${deadline.kind}-${deadline.id}`}><span className={`${styles.deadlineDot} ${daysUntil(deadline.date, today) < 0 ? styles.dotOverdue : ""}`} /><div><button className={styles.deadlineLink} onClick={() => setSection(deadline.kind === "task" ? "tasks" : "saved")}>{deadline.title}</button><span className={styles.deadlineContext}>{deadline.context}</span><span className={daysUntil(deadline.date, today) < 0 ? styles.overdue : styles.deadlineDate}>{deadlineLabel(deadline.date, today)}</span></div></li>)}</ul> : <div className={styles.quietEmpty}><CalendarDays size={29} /><h3>A little room to plan.</h3><p>Add task or personal deadlines to see what’s coming up.</p></div>}
              <p className={styles.deadlineHint}>Your earliest 4 pending deadlines, including overdue and later dates. Confirm official deadlines at the source.</p>
            </section>
          </div>
          <div className={styles.bottomGrid}>
            <section className={styles.discoveryCard}><div><span className={styles.kicker}>Stay curious</span><h2>Your next opportunity<br />could be a question away.</h2><p>Explore research, career resources, and campus events.</p><Link href="/ask">Ask Compass<ArrowRight size={16} /></Link></div><Compass className={styles.decorCompass} size={140} strokeWidth={.65} aria-hidden="true" /></section>
            <section className={`${styles.panel} ${styles.profileNudge}`}><div className={styles.profileNudgeIcon}><CircleUserRound size={23} /></div><h2>Your profile</h2><p>{progress === 5 ? "Your profile is ready. Keep your interests up to date as your plans evolve." : "Add your major and interests to keep your goals in view."}</p><div className={styles.progressLabel}><span>My profile</span><span>{progress} of 5 fields</span></div><progress value={progress} max={5} aria-label="Profile completion" /><button className={styles.textButton} onClick={() => setSection("profile")}>{progress === 5 ? "Edit profile" : "Complete profile"}<ChevronRight size={15} /></button></section>
          </div>
        </>}
        {section === "tasks" && planReady && <TaskBoard tasks={tasks} items={items} today={today} initialFilter={taskView} onAdd={createTask} onUpdate={changeTask} onRemove={deleteTask} />}
        {section === "saved" && planReady && <SavedBoard items={items} tasks={tasks} today={today} now={now} past={past} adding={adding} setAdding={setAdding} onAdd={createExternal} onChange={changeSaved} onRemove={deleteSaved} refresh={refresh} onError={setError} />}
        {section === "profile" && (profileReady ? <ProfilePanel key={profileVersion} profile={profile} email={session?.user.email} signedIn={Boolean(session)} onSave={saveProfile} /> : <div className={styles.errorBanner} role="alert">{profileError || "Your profile is unavailable."}<button className={styles.textButton} onClick={() => void refreshProfile(session?.user.id || null).catch(err => setProfileError(err.message))}>Retry loading profile</button></div>)}
      </div>}
    </div>
  </div>;
}
