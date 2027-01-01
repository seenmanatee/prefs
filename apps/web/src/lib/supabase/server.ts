import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

import { sessionCookieOptions } from "@/lib/auth/routing";

/**
 * Server-only settings. Neither name starts with NEXT_PUBLIC_, so Next.js
 * never puts them in code sent to the browser: the browser talks only to
 * this app, never to Supabase directly.
 */
export function supabaseSettings() {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_PUBLISHABLE_KEY;
  if (!url || !key) {
    throw new Error("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set (see .env.example).");
  }
  return { url, key, cookieOptions: sessionCookieOptions(process.env.NODE_ENV) };
}

/** A Supabase client for this request, keeping the session in HttpOnly cookies. */
export async function createSupabase() {
  const cookieStore = await cookies();
  const { url, key, cookieOptions } = supabaseSettings();
  return createServerClient(url, key, {
    cookieOptions,
    cookies: {
      getAll: () => cookieStore.getAll(),
      setAll(cookiesToSet) {
        try {
          for (const { name, value, options } of cookiesToSet) {
            cookieStore.set(name, value, options);
          }
        } catch {
          // Server Components cannot set cookies. That is fine: proxy.ts
          // already refreshed the session before the page rendered.
        }
      },
    },
  });
}
