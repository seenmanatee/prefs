import { getMe, listFolders } from "@prefs/api-client";
import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { logOutAction } from "@/app/auth/actions";
import { CreateFolderForm } from "@/components/folders/create-folder-form";
import { FolderItem } from "@/components/folders/folder-item";
import { apiAsCurrentUser } from "@/lib/api";

export const metadata: Metadata = { title: "Folders · prefs" };

const PAGE_SIZE = 50;

async function Folders({ searchParams }: { searchParams: PageProps<"/folders">["searchParams"] }) {
  const { cursor } = await searchParams;
  const client = await apiAsCurrentUser();
  const [me, page] = await Promise.all([
    getMe({ client }),
    listFolders({
      client,
      query: { limit: PAGE_SIZE, cursor: typeof cursor === "string" ? cursor : undefined },
    }),
  ]);
  if (me.response?.status === 401 || page.response?.status === 401) redirect("/login?next=%2Ffolders");
  // A stale or edited cursor: start from the first page.
  if (page.response?.status === 400) redirect("/folders");
  if (!me.data || !page.data) {
    throw new Error(`Loading folders failed: ${page.response?.status ?? "API unreachable"}`);
  }

  return (
    <>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">Signed in as {me.data.email}</p>
      <CreateFolderForm />
      {page.data.data.length === 0 ? (
        <p className="text-zinc-500">{cursor ? "No more folders." : "No folders yet. Create your first one above."}</p>
      ) : (
        <ul aria-label="Folders" className="flex flex-col gap-2">
          {page.data.data.map((folder) => (
            <FolderItem key={folder.id} id={folder.id} name={folder.name} />
          ))}
        </ul>
      )}
      <nav className="flex justify-between text-sm">
        {cursor ? <Link href="/folders" className="underline">First page</Link> : <span />}
        {page.data.next_cursor && (
          <Link href={`/folders?cursor=${encodeURIComponent(page.data.next_cursor)}`} className="underline">
            Next page
          </Link>
        )}
      </nav>
    </>
  );
}

export default function FoldersPage(props: PageProps<"/folders">) {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 p-8">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Your folders</h1>
        <form action={logOutAction}>
          <button type="submit" className="text-sm underline">
            Log out
          </button>
        </form>
      </header>
      <Suspense fallback={<p className="text-zinc-500">Loading…</p>}>
        <Folders searchParams={props.searchParams} />
      </Suspense>
    </main>
  );
}
