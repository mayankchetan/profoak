# Task 16 — Kestrel verification runbook (perf + VTune)

This runbook is the Kestrel half of the Task 16 acceptance pass.
The macOS half passed on 2026-07-31 (see `2026-07-31-macos-verification.md`).
Mayank runs these steps on a Kestrel compute node.
Record the outcomes in `smoke/README.md` under a "Verified" heading.

## Environment facts (probed on a login node, 2026-07-31)

- The ifx compiler module is `intel-oneapi-compilers/2024.1.0`.
  Plain `intel-oneapi` is not a module.
- The VTune module is `intel-oneapi-vtune/2024.1.0`. It loads, and `vtune` resolves.
- `perf` is **not installed** on the login node (`rpm -q perf` → not installed).
  Check the compute node in Step 2. If perf is also absent there, VTune is the only Linux collector.
- `/proc/sys/kernel/perf_event_paranoid` is `2` on the login node.
  Level 2 permits user-space profiling of your own processes. profoak needs no more.
- `nm` comes from gcc-toolset-12 and is on the default PATH.

## Prerequisites

1. Copy the test case to Kestrel.
   The source is `OAK-claude-code-demo/cases/kane/5MW_pluck_kane/` on the Mac.
   Set `TMax` to 25 s in the copy (line 6 of the `.fst`), as on macOS.
2. Install profoak on Kestrel:

       uv tool install git+https://github.com/mayankchetan/profoak.git@f/v1

3. Build OpenFAST per `docs/building.md` (Kestrel section, ifx).
   Build from the same source commit as the macOS binary if possible.

## Step 1 — allocate a compute node

    salloc -A <account> -t 2:00:00 -N 1

All later steps run inside this allocation.

## Step 2 — collector availability

    which perf; perf --version
    cat /proc/sys/kernel/perf_event_paranoid
    module load intel-oneapi-vtune/2024.1.0 && which vtune

If perf is absent on the compute node, skip Steps 4–5. Note this in the outcomes.
VTune (Step 6) then carries the verification alone.

## Step 3 — binary fitness + nm fallback re-test

    profoak check /path/to/openfast
    nm /path/to/openfast | head
    nm -D --defined-only /path/to/openfast | head

Expected: check reports "fit for profiling".
The nm re-test probes the Task 10 deferred item (no `-D` fallback in profoak).
If plain `nm` returns no symbols but `nm -D` does, record this. The fallback then becomes a must-fix.

## Step 4 — perf smoke

    profoak run 5MW_pluck_kane.fst --binary /path/to/openfast -o out-perf-a

Expected: OpenFAST terminates normally. profoak writes `stacks.folded`, `meta.json`, `report.html`.
Expected rollup: ElastoDyn dominates (macOS reference: 79.9 %). "Other" stays small (< 10 %).
If the rollup is dominated by "Other", record the top leaf names. That indicates an attribution gap.

## Step 5 — perf repeatability

    profoak run 5MW_pluck_kane.fst --binary /path/to/openfast -o out-perf-b
    profoak diff out-perf-a out-perf-b

Expected: module shares agree within a few percentage points (macOS reference: ±2 pp).

## Step 6 — VTune smoke

    module load intel-oneapi-vtune/2024.1.0
    profoak run 5MW_pluck_kane.fst --binary /path/to/openfast --collector vtune -o out-vtune-a

Expected: same pass criteria as Step 4.
If the VTune export schema is not recognized, profoak must degrade with a named message. It must keep `raw/`. Record the exact message.

## Step 7 — cross-collector agreement

    profoak diff out-perf-a out-vtune-a

Expected: perf and VTune rollups agree on the dominant module. Shares agree within a few percentage points.
If perf was unavailable, skip this step.

## Step 8 — record and close

1. Write the outcomes in `smoke/README.md` under "Verified".
2. If a step failed, file the defect before the merge.
3. If all steps passed, merge `f/v1` into `main` locally and push (Mayank's manual step).
