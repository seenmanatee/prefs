import { createClient, createConfig } from "@prefs/api-client";
import { io } from "next/cache";
import { redirect } from "next/navigation";

import { createSupabase } from "@/lib/supabase/server";

/** Server-only: the browser never sees the API's address or the token. */
export const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

/**
 * An API client that acts as the signed-in user, or a redirect to login.
 *
 * getSession() reads the session from cookies without verifying it, which is
 * fine here: we only forward the token, and the API verifies it (ADR 0005).
 */
export async function apiAsCurrentUser() {
  // Per-request work follows (the session check reads the clock), so keep it
  // out of the prerendered shell (Cache Components).
  await io();
  const supabase = await createSupabase();
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (!token) redirect("/login");
  return createClient(createConfig({ baseUrl: API_URL, auth: token }));
}
