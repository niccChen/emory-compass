import Link from "next/link";
import { BookOpenText, Compass, MessageCircle, Route } from "lucide-react";
import type { ReactNode } from "react";
import { AuthButton } from "@/components/AuthButton";

const nav = [
  { href: "/explore", label: "Explore", icon: BookOpenText },
  { href: "/ask", label: "Ask Compass", icon: MessageCircle },
  { href: "/plan", label: "My Plan", icon: Route },
];

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="site-shell">
      <header className="topbar">
        <Link className="brand" href="/">
          <span className="brand-mark"><Compass size={22} /></span>
          <span>Emory Compass</span>
        </Link>
        <nav aria-label="Primary navigation">
          {nav.map(({ href, label, icon: Icon }) => (
            <Link href={href} key={href}><Icon size={16} />{label}</Link>
          ))}
        </nav>
        <div className="topbar-actions">
          <span className="demo-pill">Source-grounded beta</span>
          <AuthButton />
        </div>
      </header>
      <main>{children}</main>
    </div>
  );
}

