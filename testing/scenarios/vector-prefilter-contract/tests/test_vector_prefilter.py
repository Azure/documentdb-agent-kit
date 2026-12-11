"""Execute the rule's actual Correct snippets against offline JS boundaries."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
RULE = REPO / "skills/vector-search/vector-knn-query.md"
HARNESS = Path(__file__).with_name("execute-snippet.cjs")


def correct_snippets(text):
    correct = text.split("## Correct\n", 1)[1].split("## References\n", 1)[0]
    blocks = re.findall(r"```javascript\n(.*?)\n```", correct, re.DOTALL)
    assert len(blocks) == 2, "Expected separate setup and application-query snippets"
    return blocks


@pytest.fixture(scope="module")
def snippets():
    return correct_snippets(RULE.read_text())


@pytest.fixture(scope="module")
def node():
    executable = shutil.which("node")
    assert executable, "Node.js is required to execute the documented JavaScript"
    return executable


def run_snippet(node, source, kind="query", **options):
    # Do not pass database passwords, API keys, or NODE_OPTIONS to the child.
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT") if key in os.environ}
    result = subprocess.run(
        [node, str(HARNESS)],
        input=json.dumps({"source": source, "kind": kind, **options}),
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
        env=env,
    )
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


def boundaries(result):
    return [event["boundary"] for event in result["events"]]


def assert_setup_contract(result):
    assert result["ok"], result
    assert result["events"] == [
        {"boundary": "collection", "name": "products"},
        {"boundary": "createIndex", "key": {"inStock": 1}},
        {"boundary": "collection", "name": "products"},
        {"boundary": "createIndex", "key": {"price": 1}},
    ]


def assert_query_contract(result, vector):
    assert result["ok"], result
    assert boundaries(result) == ["embed", "collection", "aggregate", "toArray"]
    assert result["events"][0]["text"] == "rain jacket"
    assert result["events"][1]["name"] == "products"
    assert result["events"][2]["pipeline"] == [
        {
            "$search": {
                "cosmosSearch": {
                    "path": "embedding",
                    "vector": vector,
                    "k": 10,
                    "lSearch": 100,
                    "filter": {"$and": [{"inStock": {"$eq": True}}, {"price": {"$lte": 100}}]},
                }
            }
        },
        {"$project": {"_id": 1, "title": 1, "price": 1, "score": {"$meta": "searchScore"}}},
    ]
    assert result["result"] == [
        {"_id": "fixture", "title": "Offline result", "price": 42, "score": 0.9}
    ]


def test_setup_creates_each_scalar_index_without_querying(node, snippets):
    assert_setup_contract(run_snippet(node, snippets[0], kind="setup"))


@pytest.mark.parametrize("vector", [[0.25, -0.5, 0.75], [0, -2, 1, 0.5]])
def test_valid_vector_preserves_query_and_cursor_payload(node, snippets, vector):
    result = run_snippet(
        node, snippets[1], vectorExpression=json.dumps(vector),
        dimensionsExpression=str(len(vector)),
    )
    assert_query_contract(result, vector)


@pytest.mark.parametrize("expression", [
    "[]", "[0.25, -0.5]", "[0.25, -0.5, 0.75, 1]",
    "['0.25', -0.5, 0.75]", "[NaN, -0.5, 0.75]",
    "[Infinity, -0.5, 0.75]", "[-Infinity, -0.5, 0.75]",
    "[true, -0.5, 0.75]", "[null, -0.5, 0.75]",
    "[undefined, -0.5, 0.75]", "[[], -0.5, 0.75]",
    "new Array(3)", "[0.25, , 0.75]",
    "null", "undefined", "'abc'", "42",
    "({0: 0.25, 1: -0.5, 2: 0.75, length: 3})",
    "({data: [{embedding: [0.25, -0.5, 0.75]}]})",
    "new Float32Array([0.25, -0.5, 0.75])",
])
def test_bad_vectors_rejected_before_database_boundary(node, snippets, expression):
    result = run_snippet(node, snippets[1], vectorExpression=expression)
    assert not result["ok"], result
    assert result["error"]["name"] == "TypeError"
    assert boundaries(result) == ["embed"]


@pytest.mark.parametrize("expression", ["0", "-1", "3.5", "'3'", "NaN", "Infinity", "undefined"])
def test_invalid_expected_dimensions_rejected_before_embed(node, snippets, expression):
    result = run_snippet(node, snippets[1], dimensionsExpression=expression)
    assert not result["ok"], result
    assert result["error"]["name"] == "RangeError"
    assert result["events"] == []


@pytest.mark.parametrize("boundary, expected", [
    ("embed", ["embed"]),
    ("aggregate", ["embed", "collection", "aggregate"]),
    ("toArray", ["embed", "collection", "aggregate", "toArray"]),
])
def test_query_boundary_failures_propagate_unchanged(node, snippets, boundary, expected):
    result = run_snippet(node, snippets[1], failAt=boundary)
    assert not result["ok"], result
    assert result["sameBoundaryError"]
    assert result["error"]["message"] == f"{boundary} boundary failure"
    assert boundaries(result) == expected


def test_index_setup_failure_propagates_and_stops(node, snippets):
    result = run_snippet(node, snippets[0], kind="setup", failAt="createIndex")
    assert not result["ok"], result
    assert result["sameBoundaryError"]
    assert boundaries(result) == ["collection", "createIndex"]


def test_prerequisites_are_explicit_and_publicly_sourced():
    text = RULE.read_text()
    assert text.startswith("# vector-knn-query\n")  # Rule files have no YAML front matter.
    correct = text.split("## Correct\n", 1)[1]
    for prerequisite in (
        "connected MongoDB Node.js driver `Db`", "already has a vector index",
        "`userQuery`", "`embed(text)`", "same embedding model",
        "output-dimension configuration", "cosmosSearchOptions.dimensions",
        "Do not derive it from the incoming vector's length",
        "authorized operator", "do not create indexes automatically",
        "not a statement about every BSON representation the service accepts",
        "not whether the embedding came from the correct model",
    ):
        assert prerequisite in correct
    assert "https://learn.microsoft.com/azure/documentdb/vector-search#filtered-vector-search" in text
    assert (RULE.parent / "vector-create-diskann-index.md").is_file()
    assert "nosql-docs-pr" not in text


@pytest.mark.parametrize("old, new", [
    ('{ price: 1 }', '{ cost: 1 }'),
    ('await db.collection("products").createIndex({ inStock: 1 });', ''),
])
def test_negative_control_detects_wrong_or_missing_prefilter_index(node, snippets, old, new):
    assert old in snippets[0]
    result = run_snippet(node, snippets[0].replace(old, new, 1), kind="setup")
    with pytest.raises(AssertionError):
        assert_setup_contract(result)


@pytest.mark.parametrize("old, new", [
    ('path: "embedding"', 'path: "wrongField"'),
    ('k: 10,', 'k: 5,'),
    ('lSearch: 100,', 'lSearch: 50,'),
    ('price: { $lte: 100 }', 'price: { $lte: 200 }'),
    ('score: { $meta: "searchScore" }', 'score: 1'),
    ('vector: queryVector,', 'vector: [0.25, -0.5, 0.75],'),
])
def test_negative_control_detects_query_payload_regression(node, snippets, old, new):
    assert old in snippets[1]
    result = run_snippet(node, snippets[1].replace(old, new, 1))
    with pytest.raises(AssertionError):
        assert_query_contract(result, [0.25, -0.5, 0.75])


@pytest.mark.parametrize("old, new, expression", [
    ('queryVector.length !== expectedDimensions', 'false', '[0.25, -0.5]'),
    ('typeof value !== "number" || !Number.isFinite(value)', 'false', '[NaN, -0.5, 0.75]'),
])
def test_negative_control_removing_guard_reaches_database(node, snippets, old, new, expression):
    assert old in snippets[1]
    result = run_snippet(node, snippets[1].replace(old, new, 1), vectorExpression=expression)
    assert result["ok"], result
    assert boundaries(result) == ["embed", "collection", "aggregate", "toArray"]
