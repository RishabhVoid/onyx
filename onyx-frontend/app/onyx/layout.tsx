import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Onyx – RAG Console",
  description: "Project file explorer and RAG chat interface for Onyx",
};

export default function OnyxLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
