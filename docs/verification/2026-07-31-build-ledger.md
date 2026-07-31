# SDD ledger — plan: docs/superpowers/plans/2026-07-31-profoak-v1.md

Branch: f/v1 (from a74e599 on main)
Task 1: complete (commits a74e599..e8af89b, review clean)
Task 2: complete (commits e8af89b..cb46694, review clean)
Task 3: minor (deferred): RunMeta.load raises raw TypeError (not MetaError) on malformed-but-schema-1 meta.json
Task 3: complete (commits cb46694..6c1f961, review clean)
Task 4: minor (deferred): verify profoak.data yaml ships in built wheel (namespace pkg, no package-data include) before v1 release
Task 4: complete (commits 6c1f961..ffac8e5, review clean)
Task 5: complete (commits ffac8e5..f214967, review clean)
Task 6: complete (commits f214967..7646389, review clean)
Task 7: fix round 1/5 (1 addressed, 0 open — placeholder y-coord substitution removed; commits 7b997d8..e334e2e)
Task 7: minor (deferred): 2px/40px thresholds untested; max_depth over-counts one blank row
Task 7: complete (commits 7646389..e334e2e, review clean after fix round 1)
Task 8: minor (deferred): generate_report HTML lacks escaping of case_name/notes (self-profiled trust model); brief xmlns test was unsatisfiable, replaced with src=/href= external-ref checks (accepted); render_text real signature is (march, init_rollup, run_total, meta, top_n) — CLI task must use generate_report
Task 8: complete (commits e334e2e..00a8b47, review clean)
Task 9: complete (commits 00a8b47..b904a44, review clean; brief tie-break bug fixed via dict.fromkeys, accepted)
Task 10: minor (deferred): plain 'nm' only — no 'nm -D --defined-only' Linux fallback (brief prose vs code discrepancy); may matter for dynamically-linked-only symbol tables on Kestrel
Task 10: complete (commits b904a44..f9787de, review clean)
Task 11: complete (commits f9787de..c8374f5, review clean)
Task 12: minor (deferred): sampler/xctrace Popen return codes unchecked (best-effort by design); early-exit poll() race when skip_s=0; live sample/xctrace path untested until Task 16 smoke
Task 12: complete (commits c8374f5..49ae339, review clean)
Task 13: complete (commits 49ae339..ea0bbfb, review clean)
Task 14: fix round 1/5 (1 addressed, 0 open — MetaError diagnosis for missing/corrupt stacks.folded; commits f78a5ed..8bf84ec)
Task 14: minor (deferred): CLI-level missing/corrupt-stacks tests cover report only, not diff (same code path)
Task 14: complete (commits ea0bbfb..8bf84ec, review clean after fix round 1)
Task 15: minor (deferred): README 'uv tool install profoak' aspirational until PyPI publish; Kestrel module name 'intel-oneapi' unverified
Task 15: complete (commits 8bf84ec..b97f8f7, review clean; controller committed+pushed docs on implementer role-boundary)
Task 16 (macOS): found Critical sample(1) glyph-parsing bug + Important relative-path bug; fix round 1 dispatched (macos.py regex + cli.py resolve)
Task 16: fix round 1/5 (2 addressed, 0 open — glyph regex + path resolve; commits b97f8f7..94e9f0b, re-review PASS); post-fix live re-verification dispatched
Task 16: fix round 2/5 (1 addressed — clone suffixes + allocator rules; commits 94e9f0b..fa88bae, re-review PASS w/ live check: ElastoDyn 79.9%, Other 4.8%)
Task 16: complete macOS half (smoke+repeatability+diff+banner PASS post-fixes); Kestrel half pending Mayank (perf+vtune on compute node)
FINAL REVIEW (Opus): C1 relative-outdir breaks perf/vtune (fix wave dispatched); I1 3 traceback seams; I2 macOS init-not-captured caveat; I3 README PyPI line; T4 wheel packaging RESOLVED (yaml ships, clean-venv verified); T3+T15a upgraded to must-fix (in wave); minors M1-M10 deferred: incomplete gcc-suffix strip (.N/._omp_fn/.cold bare), delta_seconds uses march share x full wall, OpenMP note only on macos, library leaf name aggregated to family, check lacks frame-pointer/opt detection, sdist ships smoke-work (add .gitignore later), smoke grep gate matches static heading, diff writes into dir_b, README lacks flag docs, paranoid parse unguarded
FINAL fix wave: 4/4 addressed (commits fa88bae..184079a, re-review PASS, 64/64 tests)
BRANCH COMPLETE: f/v1 ready; Kestrel perf+vtune verification pending Mayank
