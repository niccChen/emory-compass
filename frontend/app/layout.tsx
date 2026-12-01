/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { SavedRecordsProvider } from "@/components/SavedRecordsProvider";
import { GuestConversationImportProvider } from "@/components/GuestConversationImport";
import "./globals.css";

export const metadata: Metadata = {
  title: "Emory Academic & Career Compass",
  description: "Source-grounded research and career discovery for Emory students.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body><GuestConversationImportProvider><SavedRecordsProvider><AppShell>{children}</AppShell></SavedRecordsProvider></GuestConversationImportProvider></body>
    </html>
  );
}

