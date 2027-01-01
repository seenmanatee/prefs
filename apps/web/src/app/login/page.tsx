import type { Metadata } from "next";
import { Suspense } from "react";

import { AuthCard } from "@/components/auth/form-parts";
import { LoginForm } from "@/components/auth/login-form";

export const metadata: Metadata = { title: "Log in · prefs" };

export default function Page() {
  return (
    <AuthCard title="Log in">
      {/* Reads the URL's search params, so it renders per request. */}
      <Suspense>
        <LoginForm />
      </Suspense>
    </AuthCard>
  );
}
