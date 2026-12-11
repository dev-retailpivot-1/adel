"use client";

import Link from "next/link";
import { useAuth } from "./auth-provider";

export default function SessionMenu() {
  const { user, loading, logout } = useAuth();
  if (loading) return null;
  if (!user) {
    return (
      <Link href="/login" className="btn btn-ghost text-[11px]">
        Entrar
      </Link>
    );
  }
  return (
    <div className="flex items-center gap-2">
      <span className="font-mono text-[11px] text-muted hidden sm:inline">{user.email}</span>
      <span className="chip">{user.roles.join("/")}</span>
      <button className="btn btn-ghost text-[11px]" onClick={logout}>
        Salir
      </button>
    </div>
  );
}
