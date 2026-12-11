# Change-stream checkpoint and replay

Run from the repository root with Node.js 18+; no database, driver, credentials, or network required:

```sh
node --test testing/scenarios/change-stream-checkpoint/tests/checkpoint.test.mjs
```

The tests execute the Node.js example extracted from the [driver rule](../../../skills/driver/driver-change-stream-checkpoint.md). A simulated journal, receipt collection and checkpoint store survive between consumer invocations. Injected failures distinguish a rejected handler, a committed receipt without a checkpoint, and a committed checkpoint with a lost acknowledgement. This tests consumer ordering and replay, not service availability, token formats, retention or failover.
