import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";

import { confirmEmailLink } from "@/lib/auth/auth-flows";
import { createSupabase } from "@/lib/supabase/server";

/**
 * Links in Supabase emails land here (see supabase/templates). The token is
 * verified server-side and the session is stored in HttpOnly cookies.
 */
export async function GET(request: NextRequest) {
  const supabase = await createSupabase();
  redirect(await confirmEmailLink(supabase.auth, request.nextUrl.searchParams));
}
