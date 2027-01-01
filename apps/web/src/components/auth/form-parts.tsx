import Link from "next/link";
import type { ReactNode } from "react";

import type { FormState } from "@/lib/auth/auth-flows";

export const initialFormState: FormState = { status: "idle" };

export function AuthCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="flex flex-1 items-center justify-center p-8">
      <div className="w-full max-w-sm rounded-xl border border-zinc-200 p-6 dark:border-zinc-800">
        <h1 className="mb-6 text-2xl font-semibold tracking-tight">{title}</h1>
        {children}
      </div>
    </main>
  );
}

export function Field(props: {
  label: string;
  name: string;
  type: "email" | "password";
  autoComplete: string;
  error?: string;
  defaultValue?: string;
}) {
  const errorId = `${props.name}-error`;
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={props.name} className="text-sm font-medium">
        {props.label}
      </label>
      <input
        id={props.name}
        name={props.name}
        type={props.type}
        autoComplete={props.autoComplete}
        defaultValue={props.defaultValue}
        required
        aria-invalid={Boolean(props.error)}
        aria-describedby={props.error ? errorId : undefined}
        className="rounded-md border border-zinc-300 bg-transparent px-3 py-2 dark:border-zinc-700"
      />
      {props.error && (
        <p id={errorId} className="text-sm text-red-600 dark:text-red-400">
          {props.error}
        </p>
      )}
    </div>
  );
}

export function FormMessage({ state }: { state: FormState }) {
  if ((state.status !== "error" && state.status !== "success") || !state.message) return null;
  const tone = state.status === "error" ? "text-red-600 dark:text-red-400" : "text-green-700 dark:text-green-400";
  return (
    <p role={state.status === "error" ? "alert" : "status"} className={`text-sm ${tone}`}>
      {state.message}
    </p>
  );
}

export function SubmitButton({ pending, children }: { pending: boolean; children: ReactNode }) {
  return (
    <button
      type="submit"
      disabled={pending}
      className="rounded-md bg-zinc-900 px-3 py-2 font-medium text-white disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900"
    >
      {children}
    </button>
  );
}

export function FormLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="text-sm text-zinc-600 underline dark:text-zinc-400">
      {children}
    </Link>
  );
}

export function fieldError(state: FormState, name: "email" | "password" | "confirm") {
  return state.status === "error" ? state.fieldErrors?.[name] : undefined;
}

export function typedEmail(state: FormState) {
  return state.status === "error" ? state.values?.email : undefined;
}
