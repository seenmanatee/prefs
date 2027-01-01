"use client";

import { useActionState } from "react";

import { updatePasswordAction } from "@/app/auth/actions";

import { Field, fieldError, FormMessage, initialFormState, SubmitButton } from "./form-parts";

export function ResetPasswordForm() {
  const [state, action, pending] = useActionState(updatePasswordAction, initialFormState);

  return (
    <form action={action} className="flex flex-col gap-4">
      <Field
        label="New password (at least 10 characters)"
        name="password"
        type="password"
        autoComplete="new-password"
        error={fieldError(state, "password")}
      />
      <Field
        label="Repeat new password"
        name="confirm"
        type="password"
        autoComplete="new-password"
        error={fieldError(state, "confirm")}
      />
      <FormMessage state={state} />
      <SubmitButton pending={pending}>Save password</SubmitButton>
    </form>
  );
}
