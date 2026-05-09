import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Diffusion Image Platform",
  description: "Text-guided image generation with latent diffusion + Gemini prompt refinement.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="border-b border-ink-700 bg-ink-900/60 backdrop-blur">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
            <Link href="/" className="flex items-center gap-2">
              <span className="inline-block h-6 w-6 rounded-md bg-gradient-to-br from-accent-400 to-accent-600" />
              <span className="font-semibold tracking-tight">Diffusion Platform</span>
            </Link>
            <nav className="flex items-center gap-4 text-sm text-gray-300">
              <Link href="/" className="hover:text-white">Generate</Link>
              <Link href="/history" className="hover:text-white">History</Link>
              <a
                href="/docs"
                target="_blank"
                rel="noopener"
                className="hover:text-white"
              >
                API
              </a>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
        <footer className="mx-auto max-w-6xl px-6 py-8 text-xs text-gray-500">
          Built on latent diffusion + Gemini prompt refinement. Based on research by
          Dr. Ajay Kumar Sharma &amp; Himangi Ahuja, GITS Udaipur.
        </footer>
      </body>
    </html>
  );
}
