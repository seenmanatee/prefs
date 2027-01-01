"use client";

import { useSearchParams } from "next/navigation";
import { useActionState } from "react";

import { logInAction } from "@/app/auth/actions";

import { Field, fieldError, FormLink, FormMessage, initialFormState, SubmitButton, typedEmail } from "./form-parts";

export function LoginForm() {
  const params = useSearchParams();
  const [state, action, pending] = useActionState(logInAction, initialFormState);
  const badLink = params.get("error") === "link";

  return (
    <form action={action} className="flex flex-col gap-4">
      {badLink && state.status === "idle" && (
        <p role="alert" className="text-sm text-red-600 dark:text-red-400">
          That link is invalid or has expired. Log in, or ask for a new link.
        </p>
      )}
      <input type="hidden" name="next" value={params.get("next") ?? ""} />
      <Field label="Email" name="email" type="email" autoComplete="email" defaultValue={typedEmail(state)} error={fieldError(state, "email")} />
      <Field
        label="Password"
        name="password"
        type="password"
        autoComplete="current-password"
        error={fieldError(state, "password")}
      />
      <FormMessage state={state} />
      <SubmitButton pending={pending}>Log in</SubmitButton>
      <div className="flex justify-between">
        <FormLink href="/signup">Create an account</FormLink>
        <FormLink href="/forgot-password">Forgot password?</FormLink>
      </div>
    </form>
  );
}
