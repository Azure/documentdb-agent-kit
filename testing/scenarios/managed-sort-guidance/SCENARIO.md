# Managed Azure DocumentDB (with MongoDB compatibility): filters versus sort order

`python3 -m unittest discover -s testing/scenarios/managed-sort-guidance/tests` reads the shipped rules. It checks the index candidates in the cookbook's ordinary filter/sort examples, equality-prefix ordering candidacy, singular ordered-index option, current Learn anchors, and geospatial-only shape. It guards against the previously shipped sort-elimination claims; negative mutations check that the corrected contracts reject those regressions. It needs no database, Git history, network or model. It does not measure a query plan or a generated answer.

## Manual verification matrix (not run by CI)

These are predictions for scalar paths, not observed plans. On an **authorized disposable** collection, use 4,000 synthetic orders, one per integer `i` from 0 to 3999: `_id: i`, `tenantId: i % 2 ? "t2" : "t1"`, `total: Math.floor(i / 2) % 100`, `createdAt: new Date(1704067200000 + 1000 * i)`. This interleaves dates across tenants and totals. Use the same data, no projection, simple collation and `.limit(25)` throughout.

Record the `_id`-only baseline, then test one named candidate at a time on identical data. **A** = `{tenantId:1,total:-1}`, **S** (ESR) = `{tenantId:1,createdAt:-1,total:1}`, **R** (ERS) = `{tenantId:1,total:1,createdAt:-1}`. For ordered candidates use `{storageEngine:{enableOrderedIndex:true}}`; verify the complete `getIndexes()` entry. For the traditional control, use A only if the flag is confirmed false or absent in that entry, not simply omitted in the creation command.

| Candidate | `find(filter)` | `.sort(order)` | Expected ordering from this index, not plan selection |
|---|---|---|---|
| A, ordered | `{tenantId:{$in:["t1","t2"]}}` | `{tenantId:1,total:-1}` or `{tenantId:-1,total:1}` | Eligible forward or complete reverse: both paths match. |
| A, ordered | same | `{tenantId:1,total:1}` | Partial only: the tenant direction matches, the total direction does not. |
| A, ordered | same | `{total:-1}` | No full order from one walk: totals restart in each tenant. |
| A, ordered | `{tenantId:"t1"}` | `{total:-1}` | Ordering candidate: preceding tenant is fixed by equality. Verify actual selection and any additional sort. |
| A, ordered | `{tenantId:"t1",total:{$in:[95,97]}}` | `{tenantId:1,total:-1}` vs `{total:-1}` | Both are ordering candidates: tenant is fixed by equality; `$in` on total does not unfix it. Verify the exact plans rather than assuming pushdown. |
| A, ordered | `{total:95}` | `{tenantId:1,total:-1}` | The filter lacks the leading key, so do not claim indexed filter access; the sort matches the full index order. Verify which work the chosen plan performs. |
| A, traditional | `{tenantId:{$in:["t1","t2"]}}` | `{tenantId:1,total:-1}` | May serve the filter, not the sort. |
| S vs R, ordered | `{tenantId:"t1",total:{$gt:95}}` | `{createdAt:-1}` | S: date-order candidate within one tenant; test pushdown for this suffix-only sort with a range. R: multiple total groups break date order, but a tight range can reduce scan work. Repeat both with `$gt:10` (broad range). On S also compare `{tenantId:1,createdAt:-1}`: including the constant tenant preserves result order but changes the sort submitted to the planner. |

For each cell, run `db.orders.find(filter).sort(order).limit(25).explain("executionStats")` **without a hint**. Save the exact command, catalog entry and full winning plan. Record which index (if any) was selected, whether it supplied all/part/none of the sort **as evidenced by the plan**, and keys/docs examined and rows returned where reported. If ordering isn't exposed, record it as unknown. Compare the returned sort keys with the baseline (ties need not order identical documents), and repeat timings separately. One unchosen index is not evidence that the query was ineligible.
