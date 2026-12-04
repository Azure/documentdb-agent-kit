# MCP launch source (offline)

The root and Gemini manifests must select Microsoft's upstream GitHub repository without a ref (its default branch is `main`),
matching the manual setup template, rather than a bare registry name. The docs
must describe this source route without promising an immutable artifact or an
automatic next-restart update.

Run without third-party dependencies, Git history, Node, or a database:

```bash
python3 -m unittest discover -s testing/scenarios/mcp-launch-source/tests -v
```

The same tests are collected by `python -m pytest` from `testing/`. They inspect
the actual manifests and documentation; they never execute `npx` or a server.
Only the launch and security-relevant environment contract is fixed here, not
whole manifests or unrelated descriptions. Deliberate auth/profile/capability
changes should update the small fixture with their own review. Byte-for-byte
preservation of unrelated fields is a one-time patch-review check, not a
permanent snapshot test.
