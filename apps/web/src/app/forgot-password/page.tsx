import type { Metadata } from "next";


import { AuthCard } from "@/components/auth/form-parts";
import { ForgotPasswordForm } from "@/components/auth/forgot-password-form";

export const metadata: Metadata = { title: "Reset your password · prefs" };

export default function Page() {
  return (
    <AuthCard title="Reset your password">
      <ForgotPasswordForm />
    </AuthCard>
  );
}
