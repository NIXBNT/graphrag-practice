import type { Capability, QueueItem } from "@/lib/types";

export function visibleReviewQueue(
  queue: QueueItem[],
  capabilities: Capability[],
  hasAdminContext: boolean,
) {
  return queue.filter((item) => hasAdminContext || capabilities.includes(item.capability));
}
