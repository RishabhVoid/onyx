import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Onyx – RAG Console",
  description: "Project file explorer and RAG chat interface for Onyx",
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
