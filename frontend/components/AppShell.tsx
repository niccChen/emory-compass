/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import Link from "next/link";
import { ArrowUpRight, Compass, MessageCircle, Route, Search } from "lucide-react";
import type { ReactNode } from "react";
import { GuestConversationImportNotice } from "@/components/GuestConversationImport";
import { AuthButton } from "@/components/AuthButton";

const nav = [
  { href: "/explore", label: "Explore", icon: Search },
  { href: "/ask", label: "Ask Compass", icon: MessageCircle },
  { href: "/plan", label: "My Space", icon: Route },
];

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="site-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <div className="university-bar"><span>A STUDENT-BUILT GUIDE TO EMORY</span><a href="https://www.emory.edu/" target="_blank" rel="noreferrer">Visit Emory.edu <ArrowUpRight size={12} /></a></div>
      <header className="topbar">
        <Link className="brand" href="/" aria-label="Emory Compass home"><span className="brand-mark"><Compass size={32} strokeWidth={1.3} /></span><span className="brand-wordmark">Emory <strong>Compass</strong><small>ACADEMIC &amp; CAREER EXPLORATION</small></span></Link>
        <nav aria-label="Primary navigation">{nav.map(({ href, label, icon: Icon }) => <Link href={href} key={href}><Icon size={16} />{label}</Link>)}</nav>
        <div className="topbar-actions"><AuthButton /></div>
      </header>
      <main id="main-content"><GuestConversationImportNotice />{children}</main>
      <footer className="compass-footer"><Link href="/" className="footer-brand"><Compass size={22} />Emory Compass</Link><p>An independent student project, not an official Emory University service.<br />Always confirm details on the original source.</p><span>STAY CURIOUS. GO FURTHER.</span></footer>
    </div>
  );
}
