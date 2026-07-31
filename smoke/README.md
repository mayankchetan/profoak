# Smoke test

Use a short case (about 10 s of simulation, ElastoDyn only if possible).
A trimmed case from the OpenFAST r-test works well.

Run: `make -C smoke smoke BINARY=... CASE=...`

Pass criteria:
- The report generates.
- ElastoDyn and Glue dominate the time-marching rollup.
- Repeat the run. Module shares stay within a few points.
