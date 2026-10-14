import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata = {
  title: "Trade Digital Assistant",
  description: "Simulated trading terminal with an AI assistant. Not financial advice.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" data-theme="terminal" className={`${geistSans.variable} ${geistMono.variable}`}>
      <body className="bg-base-100 text-base-content">{children}</body>
    </html>
  );
}
