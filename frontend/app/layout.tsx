import type { Metadata } from "next";
import "./globals.css";
import { RoleProvider } from "@/lib/role-context";

export const metadata: Metadata = {
  title: "review_system",
  description: "품의문서 AI 협업 데모",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body className="bg-gray-50 text-gray-900">
        <RoleProvider>{children}</RoleProvider>
      </body>
    </html>
  );
}
