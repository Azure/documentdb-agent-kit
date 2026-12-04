# driver-change-stream-checkpoint

**Category:** Driver Best Practices · **Priority:** HIGH

## Why it matters

On Azure DocumentDB (with MongoDB compatibility), a collection change event’s `_id` is the resume token. It records a stream position, not whether the application finished its work. Saving it **before** the handler commits can skip an effect. Saving it **after** the handler commits leaves a crash window in which the same event can be handled again. Design for replay.

## Incorrect

```javascript
await saveCheckpoint(change._id);
await chargeCard(change); // a crash between these calls can skip the charge
```

Reversing the calls alone is not enough: a crash *after* a successful charge but before the checkpoint can repeat the charge.

## Correct

This Node.js example watches inserts into an **append-only payment-events collection**. Each source document has a unique, immutable business event ID (`documentKey._id`) and an `orderId`. The handler's entire effect is to create one receipt per payment event in a separate, dedicated collection. A replay matches the receipt by `_id`; `$setOnInsert` leaves it unchanged. The resume token is a different value: **the whole `change._id`**.

```javascript
async function consumePayments(events, receipts, checkpoints, { startFresh = false } = {}) {
  const key = { _id: 'payment-events:receipts:v1' };
  const checkpoint = await checkpoints.findOne(key);
  if (checkpoint === null && !startFresh) throw new Error('Missing checkpoint; choose a recovery point');
  if (checkpoint !== null && checkpoint.token == null) throw new Error('Missing token in checkpoint');

  const options = checkpoint === null ? {} : { resumeAfter: checkpoint.token };
  const stream = events.watch([{ $match: { operationType: 'insert' } }], options);
  try {
    for await (const change of stream) {
      if (change._id == null) throw new Error('Missing event resume token');
      const receipt = await receipts.updateOne(
        { _id: change.documentKey._id },
        { $setOnInsert: { orderId: change.fullDocument.orderId } },
        { upsert: true }
      );
      if (!receipt.acknowledged) throw new Error('Receipt write not acknowledged');

      const saved = await checkpoints.updateOne(key, { $set: { token: change._id } }, { upsert: true });
      if (!saved.acknowledged) throw new Error('Checkpoint write not acknowledged');
    }
  } catch (error) {
    try { await stream.close(); } catch (closeError) {
      throw new AggregateError([error, closeError], 'Consumer and cursor cleanup failed');
    }
    throw error;
  }
  await stream.close();
}
```

- **Storage and identity.** Keep the checkpoint outside the watched collection, in storage that survives a process or host restart. Use a distinct key per logical consumer, source and pipeline version. Configure both stores' write concerns for the durability your application requires; an unacknowledged write is not success. Store and reload the token as opaque BSON with all fields and types intact, not `_data`, a timestamp, a string or a plain JSON round-trip. Don't project out or rewrite the event `_id`.
- **Effects.** The receipt upsert is one atomic effect, not a separate “seen” record followed by an action. A general handler must either atomically commit the effect and its deduplication record, or have the destination honor a stable idempotency key (including when a request times out after taking effect). For external delivery, a durable outbox can be the handler's effect; its dispatcher still needs an idempotent destination. A source document ID alone does **not** distinguish multiple updates to one document. Use an application event ID or a document ID plus an application-maintained event version in that case.
- **Concurrency.** Run one active reader/writer per checkpoint. Process events serially as shown; do not let a later task advance the checkpoint over unfinished work. Multiple replicas need coordinated ownership and a way to reject stale writers, not merely a shared row. Keep the receipt/deduplication state for as long as events might be replayed.
- **First start and recovery.** `startFresh: true` is an explicit first enrollment from now, not a restart policy or a backfill. If the process stops before its first checkpoint (or a checkpoint is lost), reconcile the gap or establish a known starting point. On read, handler, cursor or checkpoint failure, stop this run. For a transient failure, have the supervisor back off and call the function again: it reloads the durable checkpoint, including when a write's outcome was unknown. If the token is rejected or no longer usable, surface the error and plan recovery; do not delete it and silently open a fresh stream.
- **Ownership.** The function closes its cursor on exit, not the shared `MongoClient`. A production shutdown path should expose a way to close an idle cursor and drain in-flight work before handing off ownership. Treat an unexpected end of iteration as a stopped reader, not evidence that the source has no further events. A killed process cannot run cleanup; the stored checkpoint and replay-safe handler are the recovery boundary.

## References

- [Change streams in Azure DocumentDB (with MongoDB compatibility)](https://learn.microsoft.com/azure/documentdb/change-streams#resume-a-change-stream) — event `_id` and `resumeAfter`; consult the same page for deployment prerequisites, historical recovery and limitations.
