import { describe, expect, it } from "vitest";
import { visibleReviewQueue } from "@/lib/review-queue";
import type { QueueItem } from "@/lib/types";

const item = (capability: QueueItem["capability"]): QueueItem => ({
  id: capability,
  kind: "Report approval",
  title: "Review",
  workspace: "Workspace",
  site: "Site",
  related: "Report",
  reason: "Pending",
  age: "now",
  exactTime: "now",
  severity: "low",
  action: "Review",
  href: "/reports",
  capability,
});

describe("visibleReviewQueue", () => {
  const queue = [item("assessment:run"), item("report:approve")];

  it("only counts tasks the persona may review", () => {
    expect(visibleReviewQueue(queue, ["assessment:run"], false)).toEqual([queue[0]]);
  });

  it("includes every task in an active admin context", () => {
    expect(visibleReviewQueue(queue, [], true)).toEqual(queue);
  });
});
