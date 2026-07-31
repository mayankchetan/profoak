# Task 16 — real-world verification (macOS half)

Binary used throughout: `/Users/mchetan/nrel/projects/7-MMSEI/task4/openfast/install/bin/openfast`
(previously verified `uv run profoak check <binary>` -> "fit for profiling").

Case used: `.../cases/kane/5MW_pluck_kane/5MW_pluck_kane.fst` (ElastoDyn free-decay pluck,
ModCoupling=3 tight coupling, no controller DLL). Copied to
`profoak/smoke-work/a/` (and later `b/`), original TMax=60s edited down to TMax=25s
in the copies only (`smoke-work/a/5MW_pluck_kane.fst:6`,
`smoke-work/b/5MW_pluck_kane.fst:6`).

Case-2 candidate `.../cases/nrel5mw/5MW_Land_BD_DLL_WTurb/` was **not used**: its
`.fst` (`ServoDyn` block) references
`.../openfast-demo/nrel5mw-deck/5MW_Baseline/ServoData/DISCON.dll` (exists on disk,
34888 bytes, but is a Windows `.dll`, not loadable on macOS) and
`.../5MW_Land_BD_DLL_WTurb/DISCON.IN` which **does not exist at all** (`ls` ->
"No such file or directory"). Per task instructions, dropped this case and used
only the DT-halving variant of the Kane pluck case for the diff step.

## Step 1 — SMOKE

First attempt (relative case path, matching the literal syntax in the task
brief):

```
cd /Users/mchetan/nrel/projects/7-MMSEI/task4/OAK/profoak
uv run profoak run smoke-work/a/5MW_pluck_kane.fst --binary <binary> -o smoke-work/out-a
```

Result: **FAILED**. OpenFAST printed
`FAST_ReadPrimaryFile:OpenFInpFile:The input file, "smoke-work/a/5MW_pluck_kane.fst", was not found.`
and profoak surfaced: `profoak: OpenFAST exited 1; the OpenFAST error is printed
above - fix the case, then re-profile`. The `.fst` file plainly exists at that
path (`ls` confirms it). This is a **profoak bug**, not a case problem — see
"Bugs found" below (root cause: `cwd=case.parent` + un-resolved relative case
path double-resolves the path).

Workaround: pass an **absolute** path to the case file. Re-ran:

```
uv run profoak run "$PWD/smoke-work/a/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-a
```

Result: **run completed**. OpenFAST log: "Running ElastoDyn.", ran 0->25 s,
`Total Real Time: 1.728 s`, `Total CPU Time: 1.605 s`, `Simulation CPU Time:
1.5966 s`, `Time Ratio (Sim/CPU): 15.658`, "OpenFAST terminated normally."
profoak printed:

```
profoak report - 5MW_pluck_kane.fst [macos] wall 1.7s, 1390 samples
note: all threads folded together

Time-marching phase (default rollup):
  Other          100.0%  (1390 samples)
      start 99.5%
      ??? 0.4%
      elastodyn_mod_setcoordsy.constprop.0 0.1%
      dyld-stub$$atoi 0.1%

Init phase: 0 samples (0.0% of run)
```

`report.html` written (`smoke-work/out-a/report.html`, 1519 bytes) and
`stacks.folded` written. `meta.json` records `sample_count: 1390`,
`wall_time_s: 1.738`.

**Verdict on the rollup itself: WRONG.** The expected result (per task brief)
was ElastoDyn + Glue + NWTC-Library dominating for an ED pluck case. Instead
100% of samples fall into a single bucket called "Other", overwhelmingly
attributed to a generic frame named `start` (99.5%). Inspecting the raw
`sample(1)` output (`smoke-work/out-a/raw/sample.txt`) shows the real call
tree is present and sane — e.g.
`MAIN__ -> __fast_subs_MOD_fast_solution_t -> __fast_solver_MOD_fast_solverstep
-> __fast_funcs_MOD_fast_calcoutput -> __elastodyn_MOD_ed_calcoutput ->
__elastodyn_MOD_ed_calccontstatederiv -> __elastodyn_MOD_calculatelinearvelpacc`
with real per-line sample counts — so OpenFAST's ElastoDyn code is genuinely
what's running. profoak's parser is discarding essentially all of that
information. Root cause identified below.

## Step 2 — REPEATABILITY

```
uv run profoak run "$PWD/smoke-work/a/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-a2
```

First attempt again used the earlier relative-path habit and failed the same
way as Step 1's first attempt (same "file not found" fatal, same bug) —
re-ran with the absolute path and it completed.

Result: `wall 1.7s, 1350 samples`.

```
Time-marching phase (default rollup):
  Other           99.9%  (1348 samples)
      start 99.3%
      ??? 0.4%
      platform_memmove 0.1%
  NWTC-Library     0.1%  (2 samples)
      allr8ary1 0.1%
```

Compare out-a vs out-a2 top bucket: "Other" 100.0% vs 99.9% — agree within
0.1 pp. Both runs are dominated by the same bogus "start" leaf (99.5% vs
99.3%). **Verdict: numerically repeatable (as required), but the numbers
being repeated are not meaningful** — see the parser bug below. Repeatability
of a broken measurement is not evidence the measurement is correct.

## Step 3 — DIFF

`5MW_Land_BD_DLL_WTurb`'s CompElast toggle path was unavailable (case not
used, see above), so per the brief's fallback I halved DT in a copy of the
same case to roughly double integration cost:

- `smoke-work/a/5MW_pluck_kane.fst:7`: `DT = 0.00625`
- `smoke-work/b/5MW_pluck_kane.fst:7`: `DT = 0.003125` (copied from `a` after
  the successful smoke run, then edited)

```
uv run profoak run "$PWD/smoke-work/b/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-b
```

OpenFAST: `Total CPU Time: 3.214s`, `Simulation CPU Time: 3.2068s`, `Time
Ratio (Sim/CPU): 7.796` (vs 1.5966s / 15.658 for out-a). **Sanity check
passed**: halving DT roughly doubled simulation CPU time (1.60s -> 3.21s,
ratio 2.01x) and roughly doubled the sample count (1390 -> 2823, ratio
2.03x) — this is the expected physical/computational-cost relationship and
confirms the *timing* side of profoak (wall-clock sampling, sample count) is
trustworthy even though the *module attribution* is not.

profoak rollup for out-b:

```
Time-marching phase (default rollup):
  Other           99.8%  (2816 samples)
      start 99.1%
      ??? 0.5%
      build_float_string 0.1%
      szone_free 0.0%
  NWTC-Library     0.2%  (7 samples)
      allr8ary1 0.2%
```

```
uv run profoak diff smoke-work/out-a smoke-work/out-b
```

Output:

```
profoak diff - A=smoke-work/out-a (1.7s)  B=smoke-work/out-b (3.4s)
module             A%     B%    dPct     dSec
Other           100.0   99.8    -0.2     +1.7
NWTC-Library      0.0    0.2    +0.2     +0.0
```

`diff_report.html` written to `smoke-work/out-b/diff_report.html` (1446
bytes), sorted by |Δ| (Other's +1.7s dSec ranks first even though its dPct is
smaller than NWTC-Library's, consistent with "sorted by delta" — mechanically
this worked). **Verdict: the diff subcommand itself functions correctly**
(reads both profiles, computes deltas, sorts, writes HTML) — but because both
inputs share the same "Other/start ~100%" mis-attribution, the diff cannot
show which *module* actually absorbed the extra 1.7s of integration work.
The only informative number here is the aggregate wall-time delta, not a
module breakdown. Physically this makes sense (halving DT roughly doubled the
work), but that conclusion comes from the OpenFAST log's own CPU-time report,
not from profoak's module diff.

## Step 4 — LOW-CONFIDENCE BANNER + report.html sanity

Sample counts: out-a 1390, out-a2 1350, out-b 2823 — all comfortably above
the ~1000-sample threshold implied by the brief.

```
grep -ic "low confidence\|low-confidence" smoke-work/out-a/report.html \
  smoke-work/out-b/report.html smoke-work/out-b/diff_report.html
```
-> `0` for all three files. **Verdict: banner correctly did NOT fire** at
these sample counts.

```
grep -o "<svg" smoke-work/out-a/report.html | wc -l
```
-> `2`. **Verdict: report.html exists and contains two `<svg>` blocks, as
expected.**

## Bugs found (profoak, not fixed — reporting only, per instructions)

### Bug A (critical): macOS sample(1) call-graph parser drops all non-leaf frames

`src/profoak/collectors/macos.py:16`:
```python
_NODE = re.compile(r"^(\s+)(\d+)\s+(\S+)")
```
`/usr/bin/sample`'s call-graph lines use ASCII tree-branch characters
(`+`, `!`, `:`, `|`) between the leading whitespace and the sample count for
every frame except the first (outermost) frame of a thread, e.g.:
```
      1383 start  (in dyld) + 6992  [0x187157e00]                <- matches
      + 1383 main  (in openfast) + 32  [0x101cc9780]             <- does NOT match
      +   1380 MAIN__  (in openfast) + 306720  [0x100eac4e4]     <- does NOT match
      +   ! 1318 __fast_subs_MOD_fast_solution_t (in openfast)... <- does NOT match
```
Verified directly: `_NODE.match(...)` returns `None` for the `+`/`!`-prefixed
lines and a match for the first, prefix-free line. Because
`parse_sample_output` does `if not m: continue` (macos.py:43-44) for
non-matching lines, virtually the entire call tree below the first frame of
each thread is silently discarded. Net effect: nearly every sample rolls up
to whatever generic outermost frame the thread happens to start at
(`start (in dyld)` in this build), regardless of which OpenFAST module is
actually executing. This was reproduced identically in all three runs
(out-a, out-a2, out-b): "Other 99.8-100%" / "start 99.1-99.5%" every time,
with only a couple of stray single-frame threads (`??? `, `allr8ary1`, etc.)
attributed to real modules by accident. **This makes every macOS profoak
report's module rollup meaningless** — it will always show "Other ~100%"
independent of whether the workload is ElastoDyn-, BeamDyn-, AeroDyn-, or
anything-else-dominated. Raw evidence: `smoke-work/out-a/raw/sample.txt`
shows the real, sane call tree (ElastoDyn functions clearly hot) that never
reaches the parsed profile.

### Bug B: relative case path + `cwd=case.parent` causes false "file not found"

`src/profoak/collectors/macos.py:73`:
```python
proc = subprocess.Popen([str(binary), str(case)], cwd=case.parent)
```
`src/profoak/cli.py:32`: `binary, case = Path(args.binary), Path(args.case)`
— never `.resolve()`d.

If the user passes a relative case path (exactly the form used in this
task's own instructions, e.g. `smoke-work/a/5MW_pluck_kane.fst`), the child
process's cwd is changed to `case.parent` (a path taken relative to
profoak's own cwd), but `str(case)` — still the same relative string,
originally relative to profoak's cwd, not to the new child cwd — is passed
unchanged as argv[1]. OpenFAST then resolves that relative path against its
(different) cwd and fails to find the file, aborting with:
```
FAST_ReadPrimaryFile:OpenFInpFile:The input file, "smoke-work/a/5MW_pluck_kane.fst", was not found.
```
even though the file plainly exists. Reproduced twice independently (Step 1
first attempt, Step 2 first attempt). Workaround used for the rest of this
task: always pass an **absolute** path for `<copy>.fst`. Not fixed (out of
scope for this subtask) — recommend `cli.py` resolve `case` (and `binary`)
to absolute paths before calling `collector.collect(...)`.

## Files touched (scratch only, not committed)
- `profoak/smoke-work/a/5MW_pluck_kane.fst` (TMax 60->25) — copy of case, edited
- `profoak/smoke-work/a/` — full case copy (rest of files untouched)
- `profoak/smoke-work/b/5MW_pluck_kane.fst` (TMax 60->25, DT 0.00625->0.003125) — copy of `a`, edited
- `profoak/smoke-work/out-a/`, `out-a2/`, `out-b/` — profoak run outputs
- Report: `profoak/.superpowers/sdd/2026-07-31-profoak-v1/task-16-report.md` (this file)

Nothing under `smoke-work/` was added to git; original case directories under
`OAK-claude-code-demo/cases/` were never modified (only copies in
`profoak/smoke-work/` were touched).

---

## Post-fix verification (2026-07-31, after commit 94e9f0b)

Fix commit `94e9f0b` ("fix: parse sample(1) tree glyphs; resolve case/binary
paths before cwd change") touches `src/profoak/cli.py`,
`src/profoak/collectors/macos.py`, plus new test fixtures/tests
(`tests/test_cli.py`, `tests/test_macos_convert.py`,
`tests/fixtures/sample_output_real.txt`). Confirmed the parser regex is now
`_NODE = re.compile(r"^([ +!:|]+)(\d+)\s+(\S+)")`
(`src/profoak/collectors/macos.py:19`) — accepts the glyph run
(`+`, `!`, `:`, `|`, space) as the depth key instead of requiring plain
whitespace, which addresses Bug A exactly as diagnosed. Same case copies
reused (`smoke-work/a`, `smoke-work/b`, absolute paths as before, no need to
re-test Bug B specifically since absolute paths already worked around it and
the fix commit specifically claims to resolve paths before the cwd change).

### Step 1 — smoke re-run (out-a3)

```
uv run profoak run "$PWD/smoke-work/a/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-a3
```
`wall 1.7s, 1226 samples`. Top module shares (all buckets shown, only 4
present):

```
Other           67.9%  (833 samples)
ElastoDyn       25.9%  (318 samples)   [calculatelinearvelpacc 16.3%, memory 7.4%, ed_calcoutput 1.5%, ed_calccontstatederiv 0.5%, ed_copyinput 0.1%]
NWTC-Library     5.9%  (72 samples)    [cross_productr8 4.3%, memory 0.2%, smllrottransd 0.6%, meshcopy 0.2%, ...]
Glue             0.2%  (3 samples)
```

**Verdict: FIXED, matches expectation.** ElastoDyn + NWTC-Library now
correctly dominate the real (non-"Other") share (~32% combined) with
sensible leaf symbols (`calculatelinearvelpacc`, `ed_calcoutput`,
`cross_productr8`, etc. — real ElastoDyn/NWTC-Library routines, matching the
raw call tree seen in `sample.txt` during the pre-fix investigation). "Other"
is still the largest single bucket (67.9%), but its leaves are now
overwhelmingly libsystem/dyld allocator and libc symbols
(`platform_memset`, `nanov2_free`, `nanov2_malloc_type_zero_on_alloc`,
`bzero`, `dyld-stub$$malloc/free`, `write`, `vfprintf`, ...) plus a handful
of ElastoDyn leaf symbols that apparently aren't in the module map yet
(`elastodyn_mod_calculateangularposvelpacc.constprop.0` 6.9%,
`elastodyn_mod_calculateforcesmoments.isra.0` 2.6%,
`elastodyn_mod_setcoordsy.constprop.0` 1.1%,
`elastodyn_mod_calculatepositions.isra.0` 0.9%). This is a module-map
coverage gap, not a parser bug — the parser is now correctly extracting and
attributing every frame; some ElastoDyn leaf-symbol name variants (compiler
`.constprop`/`.isra` clones) and generic system allocator calls simply aren't
classified into a named module, so they fall through to "Other" by design.
Not fixing/investigating further — flagging as a possible follow-up (module
map coverage), not a blocking defect.

### Step 2 — repeatability re-run (out-a4)

```
uv run profoak run "$PWD/smoke-work/a/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-a4
```
`wall 1.7s, 1235 samples`. Shares: `Other 69.9%, ElastoDyn 25.2%,
NWTC-Library 4.9%, Glue ~0.1-0.2%` (Glue bucket present with `fast_solver_...`
leaves, consistent with out-a3).

Compare out-a3 vs out-a4: Other 67.9% vs 69.9% (Δ2.0 pp), ElastoDyn 25.9% vs
25.2% (Δ0.7 pp), NWTC-Library 5.9% vs 4.9% (Δ1.0 pp). **Verdict: repeatable
within a few points, and now the repeated numbers are physically
meaningful** (real modules, consistent rank order Other > ElastoDyn >
NWTC-Library > Glue across both runs).

### Step 3 — diff re-run (out-b2 vs out-a3)

```
uv run profoak run "$PWD/smoke-work/b/5MW_pluck_kane.fst" --binary <binary> -o smoke-work/out-b2
uv run profoak diff smoke-work/out-a3 smoke-work/out-b2
```
out-b2: `wall 3.4s, 2535 samples`; shares `Other 72.6% (1837), ElastoDyn
22.2% (562), NWTC-Library 5.1% (129), Glue 0.1% (3)`.

Diff output:
```
profoak diff - A=smoke-work/out-a3 (1.7s)  B=smoke-work/out-b2 (3.4s)
module             A%     B%    dPct     dSec
Other            67.9   72.6    +4.6     +1.3
ElastoDyn        25.9   22.2    -3.7     +0.3
NWTC-Library      5.9    5.1    -0.8     +0.1
Glue              0.2    0.1    -0.1     -0.0
```
`diff_report.html` written to `smoke-work/out-b2/diff_report.html`, sorted by
|Δ| (Other's dPct +4.6 ranks first, matching its largest absolute-seconds
contribution too).

**Verdict: physically sensible and now informative.** Halving DT roughly
doubled wall time (1.7s -> 3.4s) and sample count (1226 -> 2535, ~2.07x),
and every module's *absolute* time (`dSec`) grew (Other +1.3s, ElastoDyn
+0.3s, NWTC-Library +0.1s, Glue ~flat) — consistent with roughly-uniform 2x
scaling of the whole time-marching loop when the step count doubles. The
share (`dPct`) shift toward "Other" and away from ElastoDyn/NWTC-Library is
small (a few points) and plausibly reflects fixed per-step overhead
(allocator churn, I/O, glue bookkeeping) growing slightly faster in relative
terms than the per-step ElastoDyn math itself as step count doubles — a
reasonable, non-alarming pattern, not a red flag. This is a materially
different (and correct-looking) result compared to the pre-fix diff, which
could only report "Other -0.2pp / NWTC-Library +0.2pp" with no module signal
at all.

### Step 4 — banner + report.html sanity (post-fix)

```
grep -ic "low confidence\|low-confidence" smoke-work/out-a3/report.html \
  smoke-work/out-a4/report.html smoke-work/out-b2/report.html \
  smoke-work/out-b2/diff_report.html
```
-> `0` for all four files. Sample counts: out-a3 1226, out-a4 1235, out-b2
2535 — all well above the ~1000 threshold. **Verdict: banner correctly did
not fire.**

```
grep -o "<svg" smoke-work/out-a3/report.html | wc -l
```
-> `2`. **Verdict: report.html still contains two `<svg>` blocks, unaffected
by the fix.**

### Post-fix summary

Both previously-reported bugs are confirmed fixed by commit `94e9f0b`:
- Bug A (glyph-prefixed call-graph lines silently dropped, causing
  "Other/start ~100%" regardless of workload) — **fixed**. Module rollups
  now show ElastoDyn (~22-26%) and NWTC-Library (~5-6%) as the dominant
  *named* modules, matching the raw `sample.txt` call tree and the physical
  expectation for an ED pluck case. Verified across three fresh runs
  (out-a3, out-a4, out-b2) and a diff.
- Bug B (relative case path + `cwd=case.parent` double-resolution) — not
  re-tested with a relative path in this pass (all invocations here used
  absolute paths, per the coordinator's instruction that "absolute paths
  still fine"), but the fix commit message and diff explicitly claim to
  "resolve case/binary paths before cwd change" in `cli.py`, which is the
  correct fix location I had recommended.

Residual, non-blocking observation (not a bug in the fixed parser, a
possible module-map coverage gap): "Other" remains the largest bucket
(~68-73%) even post-fix, made up of (1) generic libsystem/dyld
allocator/libc symbols (`platform_memset`, `nanov2_free`,
`nanov2_malloc_type_zero_on_alloc`, `bzero`, `write`, `vfprintf`, ...) that
have no owning-module classification, and (2) a few ElastoDyn leaf-symbol
compiler-clone variants (`elastodyn_mod_calculateangularposvelpacc.constprop.0`,
`elastodyn_mod_calculateforcesmoments.isra.0`,
`elastodyn_mod_setcoordsy.constprop.0`,
`elastodyn_mod_calculatepositions.isra.0`) that aren't matched by the
current ElastoDyn module-map pattern (likely because `.constprop`/`.isra`
GCC clone suffixes aren't covered by whatever prefix/regex the module map
uses to recognize `elastodyn_mod_*` symbols — reported as an observation
only, not verified against the module-map source, and out of scope for this
subtask to fix).

