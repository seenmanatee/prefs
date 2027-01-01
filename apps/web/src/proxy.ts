import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

import { routeFor } from "@/lib/auth/routing";
import { supabaseSettings } from "@/lib/supabase/server";

/**
 * Runs before matching requests: refreshes the Supabase session (rotating
 * cookies when the access token is near expiry) and redirects between the
 * signed-in and signed-out pages.
 *
 * This is convenience, NOT access control. The API verifies the token on
 * every call (ADR 0005), so skipping this file would expose nothing.
 */
export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });
  const { url, key, cookieOptions } = supabaseSettings();

  const supabase = createServerClient(url, key, {
    cookieOptions,
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(cookiesToSet) {
        for (const { name, value } of cookiesToSet) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of cookiesToSet) {
          response.cookies.set(name, value, options);
        }
      },
    },
  });

  // getClaims verifies the token's signature (refreshing it first if needed).
  const { data } = await supabase.auth.getClaims();
  const destination = routeFor(request.nextUrl.pathname, { signedIn: Boolean(data?.claims) });
  if (!destination) return response;

  const redirect = NextResponse.redirect(new URL(destination, request.url));
  // Keep any refreshed session cookies on the redirect too.
  for (const cookie of response.cookies.getAll()) redirect.cookies.set(cookie);
  return redirect;
}

export const config = {
  // Everything except static files and images.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|robots.txt|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
