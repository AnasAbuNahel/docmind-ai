import { describe, expect, it } from "vitest";
import { linkCitations } from "./citations";
import { SseParser } from "./sse";

describe("SseParser", () => {
  it("handles events split across chunks", () => {
    const p = new SseParser();
    expect(p.push('event: token\ndata: {"text":"Hel')).toEqual([]);
    expect(p.push('lo"}\n\nevent: done\ndata: {"message_id":3}\n\n')).toEqual([
      { event: "token", data: { text: "Hello" } },
      { event: "done", data: { message_id: 3 } },
    ]);
  });

  it("normalises CRLF line endings", () => {
    const p = new SseParser();
    expect(p.push('event: token\r\ndata: {"text":"x"}\r\n\r\n')).toHaveLength(1);
  });
});

describe("linkCitations", () => {
  it("turns known [n] markers into citation links", () => {
    expect(linkCitations("Leave is 24 days [1][3].", 3)).toBe("Leave is 24 days [1](#cite-1)[3](#cite-3).");
  });
  it("leaves unknown numbers and markdown links alone", () => {
    expect(linkCitations("See [7] and [docs](https://x.y)", 2)).toBe("See [7] and [docs](https://x.y)");
  });
});
