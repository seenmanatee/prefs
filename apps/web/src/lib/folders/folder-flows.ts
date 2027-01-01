export interface FoldersApi {
  create(name: string): Promise<number>;
  rename(id: string, name: string): Promise<number>;
  remove(id: string): Promise<number>;
}
export type FolderFormState = { status: string; message?: string; fieldError?: string; values?: { name: string } };
export function parseFolderName(_raw: string): { ok: boolean; name?: string; error?: string } {
  throw new Error("not implemented");
}
export async function createFolder(_api: FoldersApi, _form: FormData): Promise<FolderFormState> {
  throw new Error("not implemented");
}
export async function renameFolder(_api: FoldersApi, _id: string, _form: FormData): Promise<FolderFormState> {
  throw new Error("not implemented");
}
export async function deleteFolder(_api: FoldersApi, _id: string): Promise<FolderFormState> {
  throw new Error("not implemented");
}
