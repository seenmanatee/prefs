"use client";

import { useActionState } from "react";

import { createFolderAction } from "@/app/folders/actions";
import type { FolderFormState } from "@/lib/folders/folder-flows";

const idle: FolderFormState = { status: "idle" };

export function CreateFolderForm() {
  const [state, action, pending] = useActionState(createFolderAction, idle);
  const error = state.status === "error" ? (state.fieldError ?? state.message) : undefined;

  return (
    <form action={action} className="flex flex-col gap-1">
      <div className="flex gap-2">
        <label htmlFor="new-folder" className="sr-only">
          New folder name
        </label>
        <input
          id="new-folder"
          name="name"
          placeholder="New folder, e.g. Candy"
          maxLength={60}
          required
          defaultValue={state.status === "error" ? state.values?.name : undefined}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? "new-folder-error" : undefined}
          className="flex-1 rounded-md border border-zinc-300 bg-transparent px-3 py-2 dark:border-zinc-700"
        />
        <button
          type="submit"
          disabled={pending}
          className="rounded-md bg-zinc-900 px-4 py-2 font-medium text-white disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900"
        >
          Create folder
        </button>
      </div>
      {error && (
        <p id="new-folder-error" role="alert" className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}
    </form>
  );
}
