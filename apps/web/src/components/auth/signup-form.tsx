"use client";

import { useActionState } from "react";

import { signUpAction } from "@/app/auth/actions";

import { Field, fieldError, FormLink, FormMessage, initialFormState, SubmitButton, typedEmail } from "./form-parts";

export function SignUpForm() {
  const [state, action, pending] = useActionState(signUpAction, initialFormState);
  if (state.status === "success") return <FormMessage state={state} />;

  return (
    <form action={action} className="flex flex-col gap-4">
      <Field label="Email" name="email" type="email" autoComplete="email" defaultValue={typedEmail(state)} error={fieldError(state, "email")} />
      <Field
        label="Password (at least 10 characters)"
        name="password"
        type="password"
        autoComplete="new-password"
        error={fieldError(state, "password")}
      />
      <FormMessage state={state} />
      <SubmitButton pending={pending}>Sign up</SubmitButton>
      <FormLink href="/login">Already have an account? Log in</FormLink>
    </form>
  );
}
