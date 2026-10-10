import type { Metadata } from 'next';
import './globals.css';

// Sprint 1 scaffold only — no feature components (FR-1.13). Real UI lands in
// Sprints 5-8.
export const metadata: Metadata = {
  title: 'Trade Digital Assistant',
  description: 'Self-hosted, single-user AI trading workstation.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}