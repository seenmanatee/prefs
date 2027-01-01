"use client";

import { useActionState, useState } from "react";

import { deleteFolderAction, renameFolderAction } from "@/app/folders/actions";
import type { FolderFormState } from "@/lib/folders/folder-flows";

const idle: FolderFormState = { status: "idle" };

function errorOf(state: FolderFormState) {
  return state.status === "error" ? (state.fieldError ?? state.message) : undefined;
}

export function FolderItem({ id, name }: { id: string; name: string }) {
  const [editing, setEditing] = useState(false);
  const [renameState, rename, renaming] = useActionState(
    async (prev: FolderFormState, form: FormData) => {
      const result = await renameFolderAction(id, prev, form);
      if (result.status === "ok") setEditing(false);
      return result;
    },
    idle,
  );
  const [deleteState, remove, deleting] = useActionState(deleteFolderAction.bind(null, id), idle);
  const error = errorOf(renameState) ?? errorOf(deleteState);
  const inputId = `rename-${id}`;

  return (
    <li className="flex flex-col gap-1 rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-800">
      <div className="flex items-center gap-3">
        {editing ? (
          <form action={rename} className="flex flex-1 gap-2">
            <label htmlFor={inputId} className="sr-only">
              New name for {name}
            </label>
            <input
              id={inputId}
              name="name"
              defaultValue={renameState.status === "error" ? (renameState.values?.name ?? name) : name}
              maxLength={60}
              required
              autoFocus
              className="flex-1 rounded-md border border-zinc-300 bg-transparent px-2 py-1 dark:border-zinc-700"
            />
            <button type="submit" disabled={renaming} className="text-sm font-medium underline">
              Save
            </button>
            <button type="button" onClick={() => setEditing(false)} className="text-sm underline">
              Cancel
            </button>
          </form>
        ) : (
          <>
            <span className="flex-1 font-medium">{name}</span>
            <button type="button" onClick={() => setEditing(true)} className="text-sm underline">
              Rename<span className="sr-only"> {name}</span>
            </button>
            <form
              action={remove}
              onSubmit={(event) => {
                if (!window.confirm(`Delete the folder "${name}"?`)) event.preventDefault();
              }}
            >
              <button
                type="submit"
                disabled={deleting}
                className="text-sm text-red-600 underline dark:text-red-400"
              >
                Delete<span className="sr-only"> {name}</span>
              </button>
            </form>
          </>
        )}
      </div>
      {error && (
        <p role="alert" className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}
    </li>
  );
}
