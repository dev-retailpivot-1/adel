"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { useAuth } from "../../components/auth-provider";
import RequireRole from "../../components/require-role";

const TeacherCtx = createContext(null);

export function useTeacher() {
  return useContext(TeacherCtx);
}

export default function TeacherLayout({ children }) {
  const { user } = useAuth();
  const [teacherId, setTeacherId] = useState("");

  useEffect(() => {
    setTeacherId(user?.id || "");
  }, [user]);

  return (
    <RequireRole roles={["teacher", "admin"]}>
      <TeacherCtx.Provider value={{ teacherId }}>{children}</TeacherCtx.Provider>
    </RequireRole>
  );
}
