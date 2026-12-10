"""Read the kit a user installs, not a stored copy of an earlier answer."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[4]
SKILLS = ROOT / 'skills'


class ManagedSortGuidance(unittest.TestCase):
    def test_cookbook_keeps_narrow_filter_candidates(self):
        text = (SKILLS / 'indexing/index-pattern-cookbook.md').read_text(encoding='utf-8')
        # A filter-only alternative should exist; don't forbid a separate ordered candidate.
        cases = [
            (r'Equality \+ Sort$', {'status'}),
            (r'Mixed equality', {'customerId', 'status'}),
            (r'Range \+ Sort.*same field', {'createdAt'}),
            (r'Range \+ Sort.*different field', {'total'}),
            (r'Array containment', {'category', 'tags'}),
        ]
        sections = re.findall(r'^### (?:\d+\. )?([^\n]+)\n(.*?)(?=^#{2,3} |\Z)',
                              text, flags=re.MULTILINE | re.DOTALL)
        for title, required in cases:
            with self.subTest(pattern=title):
                matches = [body for heading, body in sections if re.search(title, heading, re.I)]
                self.assertEqual(len(matches), 1)
                section = matches[0]
                self.assertIn('.sort(', section, 'preserve the requested output order')
                specs = re.findall(r'\.createIndex\(\s*\{([^{}]+)\}', section)
                fields = [set(re.findall(r'(\w+)\s*:\s*-?1\b', spec)) for spec in specs]
                self.assertIn(required, fields)

    def test_cookbook_compares_ordered_esr_and_ers_for_one_query(self):
        page = (SKILLS / 'indexing/index-pattern-cookbook.md').read_text(encoding='utf-8')
        section = page.split('Equality + Sort + Range\n', 1)[1].split('\n### ', 1)[0]
        self.assertRegex(section, r'total:\s*\{\s*\$gt:')
        self.assertRegex(section, r'\.sort\(\{\s*createdAt:\s*-1')
        specs = re.findall(r'// (ESR|ERS):[^\n]*\n\s*db\.orders\.createIndex\(\s*\{([^{}]+)\}\s*,\s*'
                           r'\{\s*storageEngine:\s*\{\s*enableOrderedIndex:\s*true', section)
        self.assertCountEqual([label for label, _ in specs], ['ESR', 'ERS'])
        for label, spec in specs:
            keys = re.findall(r'(\w+)\s*:\s*(-?1)\b', spec)
            self.assertCountEqual([key for key, _ in keys[:2]], ['status', 'region'])
            suffix = [('createdAt', '-1'), ('total', '1')]
            self.assertEqual(keys[2:], suffix if label == 'ESR' else suffix[::-1])

    def assert_equality_prefix_example(self, page):
        self.assertIn('storageEngine.enableOrderedIndex', page)
        self.assertIn('how-to-migrate-ordered-indexes#match-the-sort-order', page)
        block, = [b for b in re.findall(r'```javascript\n(.*?)```', page, re.S)
                  if 'const filter =' in b and '$in' in b]
        # The skipped preceding key is fixed by scalar equality. The later $in
        # does not undo that equality; neither candidate proves plan selection.
        self.assertRegex(block, r'tenantId:\s*"t1"')
        self.assertRegex(block, r'total:\s*\{\s*\$in:')
        cases = re.findall(r'find\(filter\)\.sort\(\{([^}]*)\}\);\s*//([^\n]+)', block)
        self.assertEqual(len(cases), 2)
        keys = [re.findall(r'(\w+)\s*:\s*(-?1)\b', spec) for spec, _ in cases]
        self.assertEqual(keys, [[('tenantId', '1'), ('total', '-1')], [('total', '-1')]])
        self.assertRegex(cases[0][1].lower(), r'^\s*eligible\b')
        self.assertIn('can use index ordering', cases[1][1].lower())
        self.assertIn('fixed by equality', cases[1][1].lower())
        self.assertIn('verify with explain', cases[1][1].lower())
        self.assertNotIn('in-memory', cases[1][1].lower())

    def test_ordered_index_examples_allow_equality_fixed_prefix(self):
        page = (SKILLS / 'indexing/index-compound-esr.md').read_text(encoding='utf-8')
        self.assert_equality_prefix_example(page)
        self.assertIn('Sort-only queries can use a matching leading sort prefix without a filter', page)

    def test_explain_reference_distinguishes_full_reverse_from_skipped_prefix(self):
        page = (SKILLS / 'query-optimization/query-explain-plan.md').read_text(encoding='utf-8')
        blocks = re.findall(r'```javascript\n(.*?)```', page, re.S)
        examples = [block for block in blocks if '$in:' in block and '.sort(' in block]
        self.assertEqual(len(examples), 1, 'keep both decisions in the reference the query skill loads')
        block = examples[0]
        self.assertRegex(block, r'zone:\s*\{\s*\$in:\s*\[[^\]]+,[^\]]+\]')
        rows = re.findall(r'find\(filter\)\.sort\(\{([^}]*)\}\);\s*//([^\n]+)', block)
        sort_keys = [re.findall(r'(\w+)\s*:\s*(-?1)\b', keys) for keys, _ in rows]
        self.assertEqual(sort_keys, [[('zone', '-1'), ('priority', '1')], [('priority', '1')]])
        self.assertRegex(rows[0][1].lower(), r'^\s*eligible\b')
        self.assertRegex(rows[1][1].lower(), r'^\s*(?:ineligible|not eligible)\b')
        self.assertIn('getIndexes()', page)
        self.assertIn('storageEngine.enableOrderedIndex', page)

    def test_next_page_timestamp_and_id_tie_are_predicates(self):
        page = (SKILLS / 'query-optimizer/references/core-indexing-principles.md').read_text(encoding='utf-8')
        queries = [b for b in re.findall(r'```javascript\n(.*?)```', page, re.S)
                   if '$or:' in b and 'lastDate' in b]
        self.assertEqual(len(queries), 1, 'keep the next-page example with a timestamp tie')
        query = queries[0]
        self.assertRegex(query, r'createdAt:\s*\{\s*\$lt:\s*lastDate')
        self.assertRegex(query, r'createdAt:\s*lastDate,\s*_id:\s*\{\s*\$lt:\s*lastId')
        self.assertRegex(query, r'\.sort\(\{\s*createdAt:\s*-1,\s*_id:\s*-1')

    def test_slow_query_rubric_requires_evidence_not_key_order_alone(self):
        path = ROOT / 'evals/documentdb-quality/quality-eval.yaml'
        text = path.read_text(encoding='utf-8')
        item = text.split('  - name: slow-query-guidance-quality\n', 1)[1].split('    graders:', 1)[0]
        rubric = item.split('    rubric:', 1)[1].lower()
        self.assertIn('ordered', rubric)
        self.assertIn('filter', rubric)
        self.assertIn('equality', rubric)
        self.assertIn('created_at', rubric)
        self.assertIn('measurement', rubric)
        self.assertNotIn('gets the key order right (equality before sort)', rubric)

    def test_known_bad_prescriptions_do_not_survive_in_shipped_paths(self):
        invalid = [r'expect:\s*ixscan, no sort stage', r'(?m)^\s*- no blocking `sort` stage\.',
                   r'add sort field to the index', r'following esr[^.]*\. this eliminates in-memory\s+sort',
                   r'a sort field that immediately follows the equality prefix lets the index\s+provide already-sorted results', r'absent \(sort served by index\)']
        for area in ('indexing', 'query-optimization', 'query-optimizer'):
            for path in (SKILLS / area).rglob('*.md'):
                text = path.read_text(encoding='utf-8').lower()
                for pattern in invalid:
                    with self.subTest(file=path.name, pattern=pattern):
                        self.assertNotRegex(text, pattern)

    def assert_reviewed_option_and_anchors(self, text):
        self.assertNotIn('enableOrderedIndexes', text)
        self.assertNotIn('#sort-pushdown-rules', text)
        self.assertNotIn('#identify-ordered-versus-non-ordered-indexes', text)

    def test_reviewed_option_and_current_anchors_across_shipped_guidance(self):
        paths = [path for area in ('indexing', 'query-optimization', 'query-optimizer')
                 for path in (SKILLS / area).rglob('*.md')]
        paths.append(ROOT / 'testing/scenarios/managed-sort-guidance/SCENARIO.md')
        for path in paths:
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assert_reviewed_option_and_anchors(path.read_text(encoding='utf-8'))
        skill = (SKILLS / 'indexing/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('#match-the-sort-order', skill)
        self.assertIn('#am-i-affected', skill)

    def assert_geospatial_example(self, page):
        section = page.split('### 14. Geospatial\n', 1)[1].split('\n### ', 1)[0]
        block, = re.findall(r'```javascript\n(.*?)```', section, re.S)
        specs = re.findall(r'\.createIndex\(\s*\{([^{}]+)\}', block)
        self.assertEqual(len(specs), 1)
        self.assertRegex(specs[0], r'^\s*location:\s*"2dsphere"\s*$')
        self.assertNotIn('category', block)
        self.assertIn('$near:', block)
        self.assertIn('#geospatial-indexing-limitations', section)
        self.assertIn('Do not remove a required business filter', section)

    def test_geospatial_cookbook_uses_one_field_not_unsupported_compound_index(self):
        page = (SKILLS / 'indexing/index-pattern-cookbook.md').read_text(encoding='utf-8')
        self.assert_geospatial_example(page)

    def test_manual_matrix_agrees_with_equality_prefix_example(self):
        page = (ROOT / 'testing/scenarios/managed-sort-guidance/SCENARIO.md').read_text()
        row, = [line for line in page.splitlines() if 'total:{$in:[95,97]}' in line]
        self.assertIn('Both are ordering candidates', row)
        self.assertIn('Verify the exact plans', row)
        self.assertNotIn('no without it', row)

    def test_negative_mutations_reject_review_regressions(self):
        compound = (SKILLS / 'indexing/index-compound-esr.md').read_text(encoding='utf-8')
        for before, after in (
            ('Can use index ordering because tenantId is fixed by equality; verify with explain.',
             'In-memory sort: omitted prefix.'),
            ('tenantId: "t1"', 'tenantId: { $in: ["t1", "t2"] }'),
        ):
            with self.subTest(mutation=after):
                self.assertIn(before, compound)
                with self.assertRaises(AssertionError):
                    self.assert_equality_prefix_example(compound.replace(before, after))
        for invalid in ('enableOrderedIndexes', '#sort-pushdown-rules',
                        '#identify-ordered-versus-non-ordered-indexes'):
            with self.subTest(mutation=invalid), self.assertRaises(AssertionError):
                self.assert_reviewed_option_and_anchors(compound + '\n' + invalid)
        cookbook = (SKILLS / 'indexing/index-pattern-cookbook.md').read_text(encoding='utf-8')
        old = 'createIndex({ location: "2dsphere" })'
        self.assertIn(old, cookbook)
        with self.assertRaises(AssertionError):
            self.assert_geospatial_example(cookbook.replace(
                old, 'createIndex({ category: 1, location: "2dsphere" })'))


if __name__ == '__main__':
    unittest.main()
