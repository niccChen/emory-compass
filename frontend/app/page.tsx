import Link from "next/link";
import { ArrowRight, CalendarSearch, FlaskConical, ListChecks } from "lucide-react";

export default function Home() {
  return (
    <div className="home-page">
      <section className="hero">
        <div className="eyebrow">One place for the next academic step</div>
        <h1>Find the right door.<br /><em>Know what to do next.</em></h1>
        <p>
          Discover Emory faculty, academic events, and career resources from official sources,
          then keep every next step in one personal plan.
        </p>
        <div className="hero-actions">
          <Link className="primary-cta" href="/ask">Ask Compass <ArrowRight size={18} /></Link>
          <Link className="secondary-cta" href="/explore">Browse verified resources</Link>
        </div>
      </section>

      <section className="value-grid">
        <article><FlaskConical /><span>01</span><h2>Research discovery</h2><p>Explore faculty by department and research area, with the official profile behind every result.</p></article>
        <article><CalendarSearch /><span>02</span><h2>Events that matter</h2><p>Bring department seminars and career events into one searchable, date-aware view.</p></article>
        <article><ListChecks /><span>03</span><h2>A plan you can return to</h2><p>Save people, events, and external internships; track deadlines and the next action.</p></article>
      </section>
    </div>
  );
}

