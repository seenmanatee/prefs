"use server";

import { redirect } from "next/navigation";

import * as flows from "@/lib/auth/auth-flows";
import type { FormState } from "@/lib/auth/auth-flows";
import { safeNextPath } from "@/lib/auth/routing";
import { createSupabase } from "@/lib/supabase/server";

// Thin adapters: the rules live in lib/auth/auth-flows.ts (unit-tested).

export async function signUpAction(_prev: FormState, form: FormData): Promise<FormState> {
  const supabase = await createSupabase();
  return flows.signUp(supabase.auth, form);
}

export async function logInAction(_prev: FormState, form: FormData): Promise<FormState> {
  const supabase = await createSupabase();
  const result = await flows.logIn(supabase.auth, form);
  if (result.status !== "ok") return result;
  const next = form.get("next");
  redirect(safeNextPath(typeof next === "string" ? next : null));
}

export async function forgotPasswordAction(_prev: FormState, form: FormData): Promise<FormState> {
  const supabase = await createSupabase();
  return flows.requestPasswordReset(supabase.auth, form);
}

export async function updatePasswordAction(_prev: FormState, form: FormData): Promise<FormState> {
  const supabase = await createSupabase();
  const result = await flows.updatePassword(supabase.auth, form);
  if (result.status !== "ok") return result;
  redirect("/folders");
}

export async function logOutAction(): Promise<void> {
  const supabase = await createSupabase();
  await supabase.auth.signOut();
  redirect("/login");
}
