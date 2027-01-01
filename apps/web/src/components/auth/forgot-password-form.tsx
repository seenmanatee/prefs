"use client";

import { useActionState } from "react";

import { forgotPasswordAction } from "@/app/auth/actions";

import { Field, fieldError, FormLink, FormMessage, initialFormState, SubmitButton, typedEmail } from "./form-parts";

export function ForgotPasswordForm() {
  const [state, action, pending] = useActionState(forgotPasswordAction, initialFormState);
  if (state.status === "success") return <FormMessage state={state} />;

  return (
    <form action={action} className="flex flex-col gap-4">
      <Field label="Email" name="email" type="email" autoComplete="email" defaultValue={typedEmail(state)} error={fieldError(state, "email")} />
      <FormMessage state={state} />
      <SubmitButton pending={pending}>Send reset link</SubmitButton>
      <FormLink href="/login">Back to log in</FormLink>
    </form>
  );
}
