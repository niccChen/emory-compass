/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowUpRight, BookOpen, CalendarDays, Compass, Bookmark } from "lucide-react";
import { HomeChat } from "@/components/HomeChat";

const pathways = [
  { number: "01", icon: BookOpen, title: "Find your research people.", text: "Explore faculty interests, discover a lab, and take the first step toward a conversation.", link: "Explore research", href: "/explore" },
  { number: "02", icon: CalendarDays, title: "Be where ideas happen.", text: "Discover academic talks, career workshops, and the conversations that open new doors.", link: "Discover events", href: "/explore" },
  { number: "03", icon: Bookmark, title: "Make the next move yours.", text: "Keep your favorite people and opportunities together. Turn a possibility into a personal plan.", link: "Open my plan", href: "/plan" },
];

export default function Home() {
  return (
    <div className="compass-home">
      <section className="compass-hero" aria-labelledby="home-title">
        <div className="hero-grid">
          <div className="hero-story">
            <p className="hero-kicker"><span /> YOUR CURIOSITY. YOUR NEXT CHAPTER.</p>
            <h1 id="home-title">Big ideas.<br />New doors.<br /><em>Your Compass.</em></h1>
            <p className="hero-description">Find your people, your purpose, and your next opportunity at Emory. Start with a question. Leave with a direction.</p>
            <Link className="hero-browse" href="/explore">Explore the possibilities <ArrowUpRight size={19} /></Link>
            <div className="mascot-scene">
              <div className="mascot-orbit" aria-hidden="true"><Compass /></div>
              <Image className="hero-mascot" src="/dooley-chibi-black.png" width={1254} height={1254} sizes="(max-width: 600px) 220px, 310px" preload alt="A subtly smiling chibi Dooley skeleton with a tall black top hat, black cape, exposed ribcage, and walking cane." />
              <div className="mascot-note"><span>A LITTLE CAMPUS SPIRIT.</span><p>A whole world<br />of possibility.</p></div>
            </div>
          </div>
          <div className="hero-chat-column">
            <div className="chat-overline"><span>YOUR NEXT STEP STARTS HERE</span><ArrowDown size={16} /></div>
            <HomeChat />
            <p className="chat-footnote">Built for students. Grounded in sources. Guided by you.</p>
          </div>
        </div>
        <div className="hero-bottom"><span>RESEARCH</span><i /><span>ACADEMIC EVENTS</span><i /><span>CAREER EXPLORATION</span><a href="#possibilities">Find your direction <ArrowDown size={14} /></a></div>
      </section>
      <section className="pathways" id="possibilities" aria-labelledby="pathways-title">
        <div className="pathways-heading"><p className="eyebrow">MORE THAN A SEARCH</p><h2 id="pathways-title">A starting point for what&apos;s next.</h2><p>You bring the ambition. We help connect the dots.</p></div>
        <div className="pathway-grid">{pathways.map(({ number, icon: Icon, title, text, link, href }) => (
          <Link href={href} key={number} className="pathway-card">
            <div className="pathway-top"><Icon size={25} strokeWidth={1.6} /><span>{number}</span></div>
            <h3>{title}</h3><p>{text}</p><span className="pathway-link">{link}<ArrowUpRight size={18} /></span>
          </Link>
        ))}</div>
      </section>
    </div>
  );
}
