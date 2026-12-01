"""Offline contracts on actual Markdown; no Git, driver, model or DB required."""
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[4]
FTS = ROOT / "skills/full-text-search"
DOCS = [FTS / name for name in (
    "SKILL.md", "fts-create-search-index.md", "fts-hybrid-search.md",
    "fts-multifield-index.md", "fts-basic-search.md", "fts-phrase-search.md",
)] + [ROOT / "skills/indexing/index-text-prefer-textsearch.md"]


def fences(text):
    """Read these docs' unindented fenced blocks; reject unclosed fences."""
    blocks = []
    active = None
    lines = []
    for line in text.splitlines():
        if line.startswith("```"):
            if active is None:
                active = line[3:].strip()
                lines = []
            else:
                assert line == "```", "unexpected nested fence"
                blocks.append((active, "\n".join(lines)))
                active = None
        elif active is not None:
            lines.append(line)
    assert active is None, "unclosed fence"
    return blocks


def js_blocks(text):
    return [code for lang, code in fences(text) if lang == "javascript"]


def node(script):
    executable = shutil.which("node")
    if not executable:
        raise unittest.SkipTest("Node is required for JavaScript snippet checks")
    result = subprocess.run([executable, "-"], input=script, text=True,
                            capture_output=True, timeout=15)
    if result.returncode:
        raise AssertionError(f"Node snippet check failed: {result.stderr}")
    return result.stdout


def pipeline_from(text):
    # Execute only the documented pure builder with synthetic inputs, never a DB.
    block, = js_blocks(text)
    return json.loads(node(block + '\nconsole.log(JSON.stringify(buildHybridPipeline("fixture", [0.1, 0.2])));'))


def arms(pipeline):
    union_at = next(i for i, stage in enumerate(pipeline) if "$unionWith" in stage)
    return pipeline[:union_at], pipeline[union_at]["$unionWith"]["pipeline"]


def pipeline_contract(pipeline):
    vector, keyword = arms(pipeline)
    assert list(vector[0]) == ["$search"]
    assert list(keyword[0]) == ["$search"]
    assert keyword[0]["$search"]["index"] == "idx_description_fts"
    assert keyword[0]["$search"]["text"]["path"] == "description"
    depth = vector[0]["$search"]["cosmosSearch"]["k"]
    assert isinstance(depth, int) and 0 < depth <= 100
    assert "vector" in vector[0]["$search"]["cosmosSearch"]
    assert 0 < keyword[1]["$limit"] <= 100
    for arm in (vector, keyword):
        group_at = next(i for i, stage in enumerate(arm) if "$group" in stage)
        assert arm[group_at - 1] == {"$project": {"_id": 1, "title": 1}}
        assert arm[group_at]["$group"]["hits"] == {"$push": "$$ROOT"}
        assert arm[group_at + 1]["$unwind"]["includeArrayIndex"] == "rank"
    assert pipeline[-3]["$group"]["_id"] == "$_id"
    assert pipeline[-3]["$group"]["score"] == {"$sum": "$rrf"}
    assert pipeline[-2] == {"$sort": {"score": -1}}
    assert 0 < pipeline[-1]["$limit"] <= 100


def expression(expr, rank):
    """Tiny arithmetic interpreter for the actual extracted MQL expression.

    Not a search engine, aggregation emulator or separate copied RRF function.
    Unsupported operators fail rather than silently being treated as equivalent.
    """
    if expr == "$rank":
        return rank
    if isinstance(expr, (int, float)):
        return expr
    op, args = next(iter(expr.items()))
    values = [expression(value, rank) for value in args]
    if op == "$add":
        return sum(values)
    if op == "$divide":
        return values[0] / values[1]
    if op == "$multiply":
        result = 1
        for value in values:
            result *= value
        return result
    raise AssertionError(f"Unsupported arithmetic operator: {op}")


def score_fixture(pipeline, vector_ids, keyword_ids):
    """Already-ranked synthetic IDs only; apply documented bounds and formulas."""
    vector, keyword = arms(pipeline)
    depths = [vector[0]["$search"]["cosmosSearch"]["k"], keyword[1]["$limit"]]
    scores = {}
    for arm, ids, depth in zip((vector, keyword), (vector_ids, keyword_ids), depths):
        formula = arm[-1]["$project"]["rrf"]
        for rank, identity in enumerate(ids[:depth]):
            scores[identity] = scores.get(identity, 0) + expression(formula, rank)
    return dict(sorted(scores.items(), key=lambda pair: -pair[1])[:pipeline[-1]["$limit"]])


def authorization_contract(text):
    plain = " ".join(text.split())
    for required in (
        "Authoring an example or enablement plan is not permission to execute it.",
        "explicit authorization for that operation", "confirm the intended cluster",
        "database, collection, and index", "Unknown or wrong target: do not call",
        "do not bypass through another profile, shell, or driver",
    ):
        assert required in plain, required


class FullTextGuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hybrid = (FTS / "fts-hybrid-search.md").read_text()
        cls.pipeline = pipeline_from(cls.hybrid)

    def test_every_javascript_fence_has_valid_syntax(self):
        count = 0
        for path in DOCS:
            for code in js_blocks(path.read_text()):
                # new Function compiles but does not call mongosh snippets.
                node("new Function(" + json.dumps(code) + ");")
                count += 1
        self.assertGreater(count, 0)

    def test_pipeline_structure(self):
        pipeline_contract(self.pipeline)

    def test_overlapping_disjoint_and_empty_ranked_fixtures(self):
        cases = [
            (["a", "b"], ["b", "c"], {"a": 1/61, "b": 1/62 + 1/61, "c": 1/62}),
            (["a"], ["b"], {"a": 1/61, "b": 1/61}),
            ([], ["b"], {"b": 1/61}),
            (["a"], [], {"a": 1/61}),
            ([], [], {}),
        ]
        for vector, keyword, expected in cases:
            with self.subTest(vector=vector, keyword=keyword):
                actual = score_fixture(self.pipeline, vector, keyword)
                self.assertEqual(actual.keys(), expected.keys())
                for identity, score in expected.items():
                    self.assertAlmostEqual(actual[identity], score)

    def test_depth_and_final_result_bounds(self):
        pipeline = copy.deepcopy(self.pipeline)
        vector, keyword = arms(pipeline)
        vector[0]["$search"]["cosmosSearch"]["k"] = 1
        keyword[1]["$limit"] = 1
        self.assertEqual(set(score_fixture(pipeline, ["a", "excluded-v"], ["b", "excluded-k"])), {"a", "b"})
        pipeline[-1]["$limit"] = 1
        self.assertEqual(len(score_fixture(pipeline, ["a"], ["b"])), 1)

    def test_weighted_extracted_formula_and_ties(self):
        pipeline = copy.deepcopy(self.pipeline)
        vector, _ = arms(pipeline)
        original = vector[-1]["$project"]["rrf"]
        vector[-1]["$project"]["rrf"] = {"$multiply": [2, original]}
        actual = score_fixture(pipeline, ["a", "b"], ["b"])
        self.assertAlmostEqual(actual["a"], 2/61)
        self.assertAlmostEqual(actual["b"], 2/62 + 1/61)
        tied = score_fixture(self.pipeline, ["a"], ["b"])
        self.assertEqual(tied["a"], tied["b"])  # no tied ordering assertion

    def test_rank_offset_mutation_changes_expected_arithmetic(self):
        self.assertIn('["$rank", rrfK, 1]', self.hybrid)
        mutated = pipeline_from(self.hybrid.replace('["$rank", rrfK, 1]', '["$rank", rrfK]'))
        with self.assertRaises(AssertionError):
            self.assertAlmostEqual(score_fixture(mutated, ["a"], [])["a"], 1/61)

    def test_index_selection_and_keyword_limit_mutations_are_rejected(self):
        for before, after in (
            ('index: "idx_description_fts",', ''),
            ('{ $limit: keywordDepth },', ''),
        ):
            with self.subTest(before=before):
                self.assertIn(before, self.hybrid)
                mutated = pipeline_from(self.hybrid.replace(before, after))
                with self.assertRaises((AssertionError, KeyError)):
                    pipeline_contract(mutated)

    def test_actual_readiness_conjunction_and_negative_control(self):
        code = next(block for block in js_blocks((FTS / "fts-create-search-index.md").read_text())
                    if "const searchIndexes" in block)
        # Execute the actual mongosh readiness fragment against supplied states.
        code = code[code.index("const searchIndexes"):]
        fixture = '''
const states = [[], [{name:"wrong",status:"READY",queryable:true}],
 [{name:"idx_title_standard",status:"BUILDING",queryable:true}],
 [{name:"idx_title_standard",status:"READY",queryable:false}],
 [{name:"idx_title_standard",status:"READY",queryable:true}]];
const outcomes = states.map(rows => {
 const db = {products_10M:{aggregate: stages => {
  if (stages[0].$listSearchIndexes.name !== "idx_title_standard") throw Error("wrong index");
  return {toArray: () => rows};
 }}};
 try { BODY; return true; } catch { return false; }
});
console.log(JSON.stringify(outcomes));
'''
        self.assertEqual(json.loads(node(fixture.replace("BODY", code))), [False, False, False, False, True])
        mutated = code.replace('index.status === "READY" && index.queryable === true',
                               '(index.status === "READY" || index.queryable === true)')
        self.assertNotEqual(mutated, code)
        with self.assertRaises(AssertionError):
            self.assertEqual(json.loads(node(fixture.replace("BODY", mutated))), [False, False, False, False, True])

    def test_authorization_gate_and_mutation(self):
        text = (FTS / "SKILL.md").read_text()
        authorization_contract(text)
        with self.assertRaises(AssertionError):
            authorization_contract(text.replace("explicit authorization for that operation", "tool availability"))

    def test_preview_and_supported_operator_boundaries(self):
        skill = (FTS / "SKILL.md").read_text()
        self.assertIn("preview and off by default", skill)
        self.assertIn("wait 10 minutes", skill)
        self.assertIn("not a maximum activation time or SLA", skill)
        self.assertIn("Preserve every existing preview feature", skill)
        self.assertIn("generally available", skill)
        for path in DOCS:
            code = "\n".join(js_blocks(path.read_text()))
            self.assertNotRegex(code, r"minimumShouldMatch\s*:")
            self.assertNotRegex(code, r"dynamic\s*:\s*true")
            self.assertNotIn("getIndexes()", code)

    def test_multifield_mapping_and_downstream_filter_order(self):
        multi = js_blocks((FTS / "fts-multifield-index.md").read_text())
        capture = '''const calls = [];
const db = {runCommand: x => calls.push(x), products_10M: {aggregate: x => calls.push(x)}};
'''
        objects = json.loads(node(capture + "\n".join(multi) + '\nconsole.log(JSON.stringify(calls));'))
        fields = objects[0]["indexes"][0]["definition"]["mappings"]["fields"]
        for path in objects[1][0]["$search"]["text"]["path"]:
            self.assertIn(path, fields)
        self.assertEqual(fields["inStock"]["type"], "boolean")
        compound = objects[2][0]["$search"]["compound"]
        self.assertIn("must", compound)
        self.assertIn("filter", compound)
        basic = js_blocks((FTS / "fts-basic-search.md").read_text())[-1]
        pipeline, = json.loads(node(capture + basic + '\nconsole.log(JSON.stringify(calls));'))
        self.assertLess(next(i for i,s in enumerate(pipeline) if "$match" in s),
                        next(i for i,s in enumerate(pipeline) if "$limit" in s))

    def test_local_links_resolve_without_git(self):
        for path in DOCS:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if "://" not in link and not link.startswith("#"):
                    self.assertTrue((path.parent / link.split("#")[0]).exists(), link)


if __name__ == "__main__":
    unittest.main()
