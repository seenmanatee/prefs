import { describe, expect, it, vi } from "vitest";

import {
  createFolder,
  deleteFolder,
  parseFolderName,
  renameFolder,
  type FoldersApi,
} from "./folder-flows";

function fakeApi(status: Partial<Record<keyof FoldersApi, number>> = {}): FoldersApi {
  return {
    create: vi.fn().mockResolvedValue(status.create ?? 201),
    rename: vi.fn().mockResolvedValue(status.rename ?? 200),
    remove: vi.fn().mockResolvedValue(status.remove ?? 204),
  };
}

function form(name: string): FormData {
  const data = new FormData();
  data.set("name", name);
  return data;
}

const ID = "3f6c1b8e-3f0e-4c63-9d2e-6a1f4a2b9c10";

describe("parseFolderName (same rules as the API)", () => {
  it("trims and normalizes", () => {
    expect(parseFolderName("  Cafe\u0301 ")).toEqual({ ok: true, name: "Caf\u00e9" });
  });

  it.each([
    ["", "Give the folder a name."],
    ["   ", "Give the folder a name."],
    ["x".repeat(61), "Use at most 60 characters."],
    ["tab\there", "Folder names can't contain control characters."],
  ])("rejects %j", (raw, error) => {
    expect(parseFolderName(raw)).toEqual({ ok: false, error });
  });

  it("counts characters, not UTF-16 units (emoji count once)", () => {
    expect(parseFolderName("🍬".repeat(60))).toMatchObject({ ok: true });
  });
});

describe("createFolder", () => {
  it("sends the cleaned name", async () => {
    const api = fakeApi();

    const result = await createFolder(api, form("  Candy "));

    expect(api.create).toHaveBeenCalledWith("Candy");
    expect(result).toEqual({ status: "ok" });
  });

  it("does not call the API for an invalid name", async () => {
    const api = fakeApi();

    const result = await createFolder(api, form(" "));

    expect(api.create).not.toHaveBeenCalled();
    expect(result).toMatchObject({ status: "error", fieldError: "Give the folder a name." });
  });

  it("explains a duplicate name and keeps what was typed", async () => {
    const result = await createFolder(fakeApi({ create: 409 }), form("candy"));

    expect(result).toEqual({
      status: "error",
      fieldError: "You already have a folder with that name.",
      values: { name: "candy" },
    });
  });

  it("reports an expired session so the page can send the user to log in", async () => {
    expect(await createFolder(fakeApi({ create: 401 }), form("Candy"))).toEqual({
      status: "signed-out",
    });
  });

  it.each([500, 503, 0])("gives a generic message for status %i", async (status) => {
    const result = await createFolder(fakeApi({ create: status }), form("Candy"));

    expect(result).toMatchObject({ status: "error", message: "Something went wrong. Try again." });
  });
});

describe("renameFolder", () => {
  it("renames", async () => {
    const api = fakeApi();

    const result = await renameFolder(api, ID, form("Sweets"));

    expect(api.rename).toHaveBeenCalledWith(ID, "Sweets");
    expect(result).toEqual({ status: "ok" });
  });

  it("explains a duplicate name", async () => {
    const result = await renameFolder(fakeApi({ rename: 409 }), ID, form("Candy"));

    expect(result).toMatchObject({ fieldError: "You already have a folder with that name." });
  });

  it("says when the folder is gone (deleted elsewhere, or never yours)", async () => {
    const result = await renameFolder(fakeApi({ rename: 404 }), ID, form("Candy"));

    expect(result).toMatchObject({ status: "error", message: "That folder no longer exists." });
  });
});

describe("deleteFolder", () => {
  it("deletes", async () => {
    const api = fakeApi();

    expect(await deleteFolder(api, ID)).toEqual({ status: "ok" });
    expect(api.remove).toHaveBeenCalledWith(ID);
  });

  it("treats an already-deleted folder as done", async () => {
    expect(await deleteFolder(fakeApi({ remove: 404 }), ID)).toEqual({ status: "ok" });
  });

  it("reports failures", async () => {
    expect(await deleteFolder(fakeApi({ remove: 500 }), ID)).toMatchObject({
      status: "error",
      message: "Something went wrong. Try again.",
    });
  });
});
