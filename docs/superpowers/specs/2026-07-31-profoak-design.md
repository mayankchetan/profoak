# profoak — OpenFAST profiling toolset: design

- **Date:** 2026-07-31
- **Status:** approved by Mayank Chetan (interview 2026-07-31); ready for implementation planning
- **Repo:** standalone, uv-managed Python package (`profoak`), public on GitHub (mayankchetan)

## 1. Goal

Give OpenFAST developers a simple, reusable way to answer: **"where does the time go in this run?"** — per module, then per routine — without changing OpenFAST source code. Motivating symptom: significant slowdowns when certain modules are active; we measure before we assume.

This is a general-purpose developer tool. The tc-perf tight-coupling study is a potential early customer, not the driver.

### Non-goals (v1)

- MPI / FAST.Farm profiling
- Managed OpenFAST builds (we ship recipes, not build automation)
- A GUI (self-contained HTML reports only)
- Hardware-counter / microarchitecture reports (use the VTune GUI on the raw result dir)
- CI performance-regression tracking

## 2. Approach (decided)

**External profiler harness, pluggable collectors, one interchange format.** No OpenFAST source instrumentation. Every collector converts its raw output to **folded stacks** (Brendan Gregg format: one line per unique call stack + sample count) plus a `meta.json` sidecar. All analysis features — module rollup, flamegraph, diff, phase split — operate only on that format, so they behave identically across collectors.

Rejected alternatives:

- *Vendor-tools-first* (parse VTune/Instruments native reports as the foundation): two heavyweight version-fragile parsers, no common format, diff/flamegraph get hard.
- *Open tooling only* (no VTune collector): loses the best Fortran profiler on Kestrel's Intel Sapphire Rapids nodes for the cost of one thin converter.

VTune's role is deliberately quarantined: it is one collector plugin. If its export format drifts, the plugin degrades with a clear error; the tool still works via `perf`. Deep VTune analyses (memory-bound, microarch) are reached by opening the kept raw result dir in the VTune GUI — profoak collects with VTune, it does not reimplement it.

## 3. Platforms and collectors (v1)

| Platform | Collector | Mechanism |
|---|---|---|
| Kestrel / Linux | `perf` (default) | `perf record -g` → `perf script` → folded stacks |
| Kestrel / Linux | `vtune` (opt-in) | `vtune -collect hotspots` → CLI report export → folded stacks |
| macOS | `macos` | `xctrace` (Xcode) with automatic fallback to `sample` (CLT-only) |

Compilers: gfortran (macOS) and ifx/ifort (Kestrel). Symbol handling must tolerate both manglings (case, trailing underscores).

Collector auto-selection: macOS → `macos`; Linux → `perf`; `--collector vtune` opts in explicitly.

## 4. CLI

```
profoak check  <binary>                # binary fitness: symbols? frame pointers? opt level?
profoak run    <case.fst> [--collector perf|vtune|macos] [--binary PATH]
                          [--skip SECONDS] [-o OUTDIR]
profoak report <outdir>                # module rollup (text + HTML) + flamegraph
profoak diff   <outdir-A> <outdir-B>   # delta rollup + differential flamegraph
```

`run` = fitness check → launch OpenFAST under the collector → convert to folded stacks → auto-run `report`.

### Output directory layout

```
outdir/
  raw/            # perf.data | VTune result dir | xctrace bundle — kept for native GUIs
  stacks.folded   # interchange format
  meta.json       # binary path+hash, platform, collector, case, wall time, sample count, timestamp
  report.html     # self-contained: rollup tables + embedded flamegraph
```

## 5. Module attribution

Ordered rules, shipped as YAML, user-extensible via `--modulemap extra.yaml`:

1. **Prefix table** (case-insensitive, trailing-underscore-tolerant): `AD_`/`ADI_` → AeroDyn; `BD_` → BeamDyn; `ED_` → ElastoDyn; `HD_`/`Morison_`/`WAMIT*` → HydroDyn; `SD_` → SubDyn; `MD_` → MoorDyn; `IfW_`/`FlowField_` → InflowWind; `SrvD_` → ServoDyn; `SeaSt_`/`Waves*` → SeaState; `FAST_`/`Solve*` → Glue/solver; `NWTC_`/`ModMesh*` → NWTC-Library; etc.
2. **Library caller-attribution**: frames in `libmkl*`/`libopenblas`/`liblapack`/`libm`/Fortran runtime (`_gfortran_*`, `for_*`)/memcpy — walk up the stack to the first OpenFAST frame; credit that module; keep the leaf visible (e.g. "BeamDyn 34%, of which 28% in LAPACK `dgbsv`").
3. **Fallback**: unmatched → "Other", listed by symbol in the report so mapping gaps are visible, never silently mis-bucketed.

Rollup semantics: module % = **self time** summed over the module's frames (with rule 2), so columns sum to ~100%. Inclusive-time questions belong to the flamegraph.

## 6. Initialization cost: phase split + skip

Two complementary mechanisms, both v1:

- **Phase splitting (report layer, automatic).** Stacks passing through `FAST_InitializeAll` / `*_Init` glue / `FAST_Solution0` → **Init** bucket; stacks through `FAST_Solution` / `FAST_UpdateStates` → **Time-marching**. Default module rollup shows time-marching only; an Init summary section keeps pathological init visible. Works post-hoc on any collected profile, identical across collectors, no flags.
- **`--skip <seconds>` (collector layer).** Start collection after N wall-clock seconds: `perf record --delay`, `vtune -start-paused -resume-after`, delayed attach on macOS. For skipping early time-marching transients and bounding raw-profile size on long runs.

## 7. Diff mode

`profoak diff A B`:

- Delta rollup table sorted by |Δ module %| and Δ absolute time.
- Differential flamegraph (standard folded-stack technique).
- Refuses pairs whose `meta.json` case identity mismatches unless `--force` (diffing different cases is the classic self-deception).

## 8. Binary fitness + build recipes

`check` inspects the binary (ELF headers / `nm` / `dsymutil`): symbols present, frame pointers kept, not `-O0`. On failure it refuses (override: `--force`) and prints the matching recipe snippet.

Recipes ship as documentation (`docs/building.md`) with copy-pasteable CMake flag blocks per platform: optimized-with-symbols (`-g -O2`, `-fno-omit-frame-pointer` or ifx equivalent, no stripping).

## 9. Error handling

Failure modes are mostly environmental; the tool diagnoses crisply:

- **Unfit binary** → named defect + recipe snippet (see §8).
- **Collector unavailable** → `perf_event_paranoid` detected and named (likely first-run failure on shared nodes; message suggests the VTune collector as alternate); `vtune` missing → names the `module load`; `xctrace` missing → auto-fallback to `sample` with a degradation note (fixed 1 ms interval, weaker inlining).
- **OpenFAST run fails** → abort profiling, surface OpenFAST's error verbatim, keep `raw/`. Never mask a simulation error as a profiling error.
- **Converter failure (VTune drift risk)** → validate export schema before parsing; on mismatch: "VTune version X export not recognized", keep raw dir (GUI still works), point to `perf`. A broken plugin degrades, never blocks.
- **Thin samples** (< ~1000 total) → low-confidence banner suggesting longer TMax.

Threading: OpenMP builds fold all threads' stacks together, noted in the report. MPI out of scope (§1).

## 10. Testing

Pipeline is testable without profilers or OpenFAST installed:

- **Converter unit tests**: checked-in raw fixtures (small `perf script` output, VTune CSV export, `sample`/xctrace text) → exact folded-stack assertions. VTune version drift is caught here, in CI, not by users.
- **Modulemap tests**: real symbol names from both compilers → expected module; stack-walk test for caller-attribution.
- **Report/diff golden tests**: synthetic folded files → golden rollups; synthetic pair → known deltas.
- **Smoke test** (`make smoke`, manual, per platform): bundled 10 s ElastoDyn-only case → report generates; ElastoDyn + Glue dominate. Run on a Mac and on Kestrel before tagging a release.

## 11. v1 acceptance

On one real "module X makes it slow" case: `profoak run` twice + `profoak diff` names the responsible module and its top routines, on both macOS (gfortran) and Kestrel (ifx, both collectors), with module shares stable within a few percentage points across repeat runs.

## 12. v2 candidates

- MPI / FAST.Farm awareness
- Hardware-counter summaries (memory-bound vs compute-bound) via the VTune plugin
- CI regression tracking (profile per PR, alert on module-share shifts)
- Sim-time (not wall-clock) windowing via OpenFAST output-timestamp correlation
