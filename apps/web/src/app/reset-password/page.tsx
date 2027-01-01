import type { Metadata } from "next";


import { AuthCard } from "@/components/auth/form-parts";
import { ResetPasswordForm } from "@/components/auth/reset-password-form";

export const metadata: Metadata = { title: "Choose a new password · prefs" };

export default function Page() {
  return (
    <AuthCard title="Choose a new password">
      <ResetPasswordForm />
    </AuthCard>
  );
}
