"use server";

import {
  createFolder as apiCreateFolder,
  deleteFolder as apiDeleteFolder,
  renameFolder as apiRenameFolder,
  type Client,
} from "@prefs/api-client";
import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { apiAsCurrentUser } from "@/lib/api";
import * as flows from "@/lib/folders/folder-flows";
import type { FolderFormState, FoldersApi } from "@/lib/folders/folder-flows";

// Thin adapters: the rules live in lib/folders/folder-flows.ts (unit-tested).
// The API decides ownership; a tampered folder id just gets a 404.

async function status(call: Promise<{ response?: Response }>): Promise<number> {
  try {
    return (await call).response?.status ?? 0;
  } catch {
    return 0;
  }
}

function foldersApi(client: Client): FoldersApi {
  return {
    create: (name) => status(apiCreateFolder({ client, body: { name } })),
    rename: (id, name) => status(apiRenameFolder({ client, path: { folder_id: id }, body: { name } })),
    remove: (id) => status(apiDeleteFolder({ client, path: { folder_id: id } })),
  };
}

function settle(result: FolderFormState): FolderFormState {
  if (result.status === "signed-out") redirect("/login?next=%2Ffolders");
  if (result.status === "ok") refresh(); // re-render the list with fresh data
  return result;
}

export async function createFolderAction(_prev: FolderFormState, form: FormData) {
  return settle(await flows.createFolder(foldersApi(await apiAsCurrentUser()), form));
}

export async function renameFolderAction(id: string, _prev: FolderFormState, form: FormData) {
  return settle(await flows.renameFolder(foldersApi(await apiAsCurrentUser()), id, form));
}

export async function deleteFolderAction(id: string) {
  return settle(await flows.deleteFolder(foldersApi(await apiAsCurrentUser()), id));
}
