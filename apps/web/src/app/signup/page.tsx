import type { Metadata } from "next";


import { AuthCard } from "@/components/auth/form-parts";
import { SignUpForm } from "@/components/auth/signup-form";

export const metadata: Metadata = { title: "Create your account · prefs" };

export default function Page() {
  return (
    <AuthCard title="Create your account">
      <SignUpForm />
    </AuthCard>
  );
}
