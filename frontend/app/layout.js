import { Archivo, Chivo_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import ThemeProvider from "../components/theme-provider";
import ThemeToggle from "../components/theme-toggle";
import AuthProvider from "../components/auth-provider";
import SessionMenu from "../components/session-menu";

const archivo = Archivo({
  subsets: ["latin"],
  variable: "--font-archivo",
});

const chivoMono = Chivo_Mono({
  subsets: ["latin"],
  variable: "--font-chivo-mono",
});

export const metadata = {
  title: "Adaptive Learning System",
  description: "Panel de control de la evidencia de aprendizaje.",
};

function Mark() {
  return (
    <span className="inline-flex items-center justify-center h-6 w-6 border border-line-strong rounded-sm">
      <span className="h-1.5 w-1.5 bg-accent" />
    </span>
  );
}

export default function RootLayout({ children }) {
  return (
    <html lang="es" className={`${archivo.variable} ${chivoMono.variable}`}>
      <body className="min-h-[100dvh] flex flex-col bg-bg text-ink font-sans">
        <AuthProvider>
        <ThemeProvider>
          <a
            href="#contenido"
            className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:bg-accent focus:text-accent-ink focus:px-3 focus:py-1.5 focus:rounded-md focus:text-xs focus:font-mono"
          >
            Saltar al contenido
          </a>

          <header className="border-b border-line bg-surface">
            <div className="max-w-[1400px] mx-auto px-5 h-12 flex items-center justify-between gap-4">
              <Link href="/" className="flex items-center gap-2.5 shrink-0 min-w-0">
                <Mark />
                <span className="text-[13px] font-semibold tracking-tightest">
                  Adaptive Learning
                </span>
                <span className="label hidden md:inline">/ evidencia</span>
              </Link>

              <div className="flex items-center gap-1 min-w-0 flex-1 justify-end">
                <nav className="flex items-center text-[12px] overflow-x-auto min-w-0">
                  <Link href="/" className="px-2.5 py-1.5 text-muted hover:text-ink transition-colors whitespace-nowrap">
                    Inicio
                  </Link>
                  <Link href="/student" className="px-2.5 py-1.5 text-muted hover:text-ink transition-colors whitespace-nowrap">
                    Estudiante
                  </Link>
                  <Link href="/teacher" className="px-2.5 py-1.5 text-muted hover:text-ink transition-colors whitespace-nowrap">
                    Docente
                  </Link>
                  <Link href="/admin" className="px-2.5 py-1.5 text-muted hover:text-ink transition-colors whitespace-nowrap">
                    Administración
                  </Link>
                </nav>
                <ThemeToggle />
                <SessionMenu />
              </div>
            </div>
          </header>

          <main id="contenido" className="flex-1 max-w-[1400px] w-full mx-auto px-5 py-8" tabIndex={-1}>
            {children}
          </main>

          <footer className="border-t border-line mt-12">
            <div className="max-w-[1400px] mx-auto px-5 h-11 flex items-center justify-between text-[10px] font-mono text-faint">
              <span>Adaptive Learning System — MVP</span>
              <span>evidencia antes que desempeño</span>
            </div>
          </footer>
        </ThemeProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
