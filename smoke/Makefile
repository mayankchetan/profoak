# Manual smoke test. Not CI. Run on each platform before a release.
# Usage: make smoke BINARY=/path/to/openfast CASE=/path/to/short-case.fst
BINARY ?= $(error set BINARY=/path/to/openfast)
CASE   ?= $(error set CASE=/path/to/short-case.fst)

smoke:
	uv run profoak check $(BINARY)
	rm -rf smoke-out && uv run profoak run $(CASE) --binary $(BINARY) -o smoke-out
	@grep -q "Time-marching" smoke-out/report.html && echo "SMOKE PASS"
