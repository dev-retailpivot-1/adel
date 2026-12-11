"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "./auth-provider";

export default function RequireRole({ roles, children }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  const allowed =
    user && (!roles || roles.some((r) => (user.roles || []).includes(r)));

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    else if (!allowed) router.replace("/");
  }, [user, loading, allowed, router]);

  if (loading || !allowed) {
    return (
      <div className="border border-line rounded-lg bg-surface p-10 text-center text-[12px] text-muted">
        Cargando…
      </div>
    );
  }
  return children;
}
