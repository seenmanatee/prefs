type AuthError = { code?: string; message: string } | null;
type Result = Promise<{ error: AuthError }>;

export interface AuthClient {
  signUp(credentials: { email: string; password: string }): Result;
  signInWithPassword(credentials: { email: string; password: string }): Result;
  resetPasswordForEmail(email: string): Result;
  updateUser(attributes: { password: string }): Result;
  verifyOtp(params: { token_hash: string; type: "email" | "recovery" | "email_change" }): Result;
}

export type FormState = { status: string; message?: string; fieldErrors?: Record<string, string> };

export async function signUp(_auth: AuthClient, _form: FormData): Promise<FormState> {
  throw new Error("not implemented");
}
export async function logIn(_auth: AuthClient, _form: FormData): Promise<FormState> {
  throw new Error("not implemented");
}
export async function requestPasswordReset(_auth: AuthClient, _form: FormData): Promise<FormState> {
  throw new Error("not implemented");
}
export async function updatePassword(_auth: AuthClient, _form: FormData): Promise<FormState> {
  throw new Error("not implemented");
}
export async function confirmEmailLink(_auth: AuthClient, _params: URLSearchParams): Promise<string> {
  throw new Error("not implemented");
}
