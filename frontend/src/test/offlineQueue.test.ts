import { beforeEach, describe, expect, it } from "vitest";
import { enqueueOfflineMutation, readOfflineQueue } from "../utils/offlineQueue";

describe("offlineQueue", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("queues offline habit mutations with unique operation IDs", () => {
    const op1 = enqueueOfflineMutation("habit-1", { status: "completed" });
    const op2 = enqueueOfflineMutation("habit-2", { status: "completed" });
    const queue = readOfflineQueue();
    expect(queue).toHaveLength(2);
    expect(op1.operation_id).not.toEqual(op2.operation_id);
  });
});
