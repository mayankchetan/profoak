# profoak

Profiling toolset for OpenFAST. It answers one question: where does the
time go, per module?

- Collectors: `perf` (Linux), VTune (opt-in, Linux), `sample`+`xctrace` (macOS).
- One interchange format: folded stacks. All features work the same on
  every collector.
- Reports: module rollup (text + HTML), flamegraphs, Init vs
  Time-marching split, profile diffs.

## Install

    uv tool install git+https://github.com/mayankchetan/profoak    # or: uv sync inside this repo

PyPI publication is planned. Until then, install from the git repo.

## Quick start

    profoak check ./openfast
    profoak run case.fst --binary ./openfast
    profoak run case.fst --binary ./openfast -o after/
    profoak diff before/ after/

Build flags for a profiling binary: see `docs/building.md`.
Design: `docs/superpowers/specs/2026-07-31-profoak-design.md`.
