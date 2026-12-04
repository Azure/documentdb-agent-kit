# Sample scaffold — offline documentation contract

From the repository root, using Python 3.10+ and only the standard library:

```sh
python3 -m unittest discover -s testing/scenarios/sample-scaffold/tests -v
```

No container fixture, package installation, network, model, or credentials are
needed. The tests also fit pytest's existing `scenarios/<name>/tests/` discovery;
there is no autouse container fixture to override. Do not run live scenarios as
part of this check. For stronger isolation, use an empty environment and temporary
HOME/TMPDIR under your test output directory, and your OS's network-deny sandbox.

The suite executes the **actual Python Markdown excerpt** behind an AST gate with
fake `os`, `dotenv`, and `pymongo` modules. It checks missing/blank required values,
unchanged valid values, no output, and explicit loader arguments. Mocked loading
checks wiring, not the real python-dotenv implementation or filesystem precedence.
The documented unsafe baseline and mutations (early factory, whitespace accepted)
are negative controls: each is shown to violate the same early-failure contract.

The dotenv parser covers only the committed blank `KEY=value` example. The AST
inventory covers literal accesses in this excerpt and synthetic default/bracket/
conditional fixtures, not arbitrary application code. Explicit consumer mappings
include container and MCP keys; missing documentation and unknown consumers fail.
Prose, links, and README clause checks are **static regression guards**, not proof
that an agent follows the instructions, a client loads skills, or any live database,
provider, index lifecycle, or semantic retrieval works. No embedding helper is
included or executed. Validate front matter separately with the repository's
`scripts/validate-skills.ps1` (or an available YAML parser); no new schema is added.
