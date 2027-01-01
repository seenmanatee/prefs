/**
 * What the folder forms do, with the API injected so the rules are
 * unit-tested. Names are checked here with the API's own rules for a quick
 * answer; the API checks again and stays the authority.
 */

/** Calls the API and returns the HTTP status (0 if it was unreachable). */
export interface FoldersApi {
  create(name: string): Promise<number>;
  rename(id: string, name: string): Promise<number>;
  remove(id: string): Promise<number>;
}

export type FolderFormState =
  | { status: "idle" }
  | { status: "ok" }
  | { status: "signed-out" }
  | { status: "error"; message?: string; fieldError?: string; values?: { name: string } };

const MESSAGES = {
  empty: "Give the folder a name.",
  tooLong: "Use at most 60 characters.",
  control: "Folder names can't contain control characters.",
  duplicate: "You already have a folder with that name.",
  gone: "That folder no longer exists.",
  generic: "Something went wrong. Try again.",
} as const;

const MAX_NAME = 60;
const CONTROL_CHARACTER = /\p{Cc}/u;

export function parseFolderName(
  raw: string,
): { ok: true; name: string } | { ok: false; error: string } {
  const name = raw.normalize("NFC").trim();
  if (!name) return { ok: false, error: MESSAGES.empty };
  // Count code points like Python's len() on the API side, so an emoji is one.
  if ([...name].length > MAX_NAME) return { ok: false, error: MESSAGES.tooLong };
  if (CONTROL_CHARACTER.test(name)) return { ok: false, error: MESSAGES.control };
  return { ok: true, name };
}

function rawName(form: FormData): string {
  const value = form.get("name");
  return typeof value === "string" ? value : "";
}

function fromStatus(status: number, success: number, typed: string): FolderFormState {
  if (status === success) return { status: "ok" };
  if (status === 401) return { status: "signed-out" };
  if (status === 409) {
    return { status: "error", fieldError: MESSAGES.duplicate, values: { name: typed } };
  }
  if (status === 404) return { status: "error", message: MESSAGES.gone };
  return { status: "error", message: MESSAGES.generic, values: { name: typed } };
}

export async function createFolder(api: FoldersApi, form: FormData): Promise<FolderFormState> {
  const typed = rawName(form);
  const parsed = parseFolderName(typed);
  if (!parsed.ok) return { status: "error", fieldError: parsed.error, values: { name: typed } };
  return fromStatus(await api.create(parsed.name), 201, typed);
}

export async function renameFolder(
  api: FoldersApi,
  id: string,
  form: FormData,
): Promise<FolderFormState> {
  const typed = rawName(form);
  const parsed = parseFolderName(typed);
  if (!parsed.ok) return { status: "error", fieldError: parsed.error, values: { name: typed } };
  return fromStatus(await api.rename(id, parsed.name), 200, typed);
}

export async function deleteFolder(api: FoldersApi, id: string): Promise<FolderFormState> {
  const status = await api.remove(id);
  // Already gone (another tab deleted it) is what the user wanted anyway.
  if (status === 204 || status === 404) return { status: "ok" };
  if (status === 401) return { status: "signed-out" };
  return { status: "error", message: MESSAGES.generic };
}
