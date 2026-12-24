import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusCard } from "./status-card";

describe("StatusCard", () => {
  it("says the API is up and lists each check", () => {
    render(<StatusCard status={{ state: "up", checks: { postgres: "ok", redis: "ok" } }} />);

    expect(screen.getByRole("heading", { name: "API is up" })).toBeInTheDocument();
    expect(screen.getByText("postgres")).toBeInTheDocument();
    expect(screen.getByText("redis")).toBeInTheDocument();
    expect(screen.getAllByText("ok")).toHaveLength(2);
  });

  it("names the failing dependency when degraded", () => {
    render(
      <StatusCard status={{ state: "degraded", checks: { postgres: "ok", redis: "error" } }} />,
    );

    expect(screen.getByRole("heading", { name: "API is degraded" })).toBeInTheDocument();
    expect(screen.getByText("error")).toBeInTheDocument();
  });

  it("tells the developer how to start the API when it is down", () => {
    render(<StatusCard status={{ state: "down" }} />);

    expect(screen.getByRole("heading", { name: "API is unreachable" })).toBeInTheDocument();
    expect(screen.getByText(/make dev/)).toBeInTheDocument();
  });

  it("announces status changes to screen readers", () => {
    render(<StatusCard status={{ state: "down" }} />);

    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});
