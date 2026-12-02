import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { ChatMessage } from "../lib/types";
import { MessageView } from "./MessageView";

const source = { number: 1, chunk_id: 9, document_id: 2, document_title: "Handbook", page: 4, excerpt: "24 days of leave" };

describe("MessageView", () => {
  it("renders citation chips that open the source", async () => {
    const onCite = vi.fn();
    const msg: ChatMessage = { id: 1, role: "assistant", content: "You get **24 days** [1].", sources: [source] };
    render(<MessageView message={msg} onCite={onCite} />);
    expect(screen.getByText("24 days")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "1" }));
    expect(onCite).toHaveBeenCalledWith(source);
    expect(screen.getByText("Handbook")).toBeInTheDocument();
  });

  it("shows errors", () => {
    render(<MessageView message={{ id: 2, role: "assistant", content: "", sources: [], error: "AI busy" }} onCite={() => {}} />);
    expect(screen.getByText("AI busy")).toBeInTheDocument();
  });
});
