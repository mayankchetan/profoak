"""profoak command-line interface."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .collectors import get_collector
from .collectors.base import CollectorError
from .diffs import DiffError, generate_diff
from .fitness import check_binary
from .folded import total_samples, write_folded
from .meta import MetaError, RunMeta, sha256_of
from .modulemap import ModuleMap
from .report import generate_report


class CliError(Exception):
    pass


def _cmd_check(args) -> int:
    result = check_binary(Path(args.binary))
    for p in result.problems:
        print(f"profoak: {p}", file=sys.stderr)
    if result.ok:
        print(f"{args.binary}: fit for profiling")
    return 0 if (result.ok or args.force) else 1


def _cmd_run(args) -> int:
    # Collectors launch the OpenFAST process with cwd=case.parent; relative
    # paths must be resolved before that cwd change or the binary/case can
    # no longer be found from the new working directory.
    binary, case = Path(args.binary).resolve(), Path(args.case).resolve()
    fit = check_binary(binary)
    if not fit.ok and not args.force:
        raise CliError(fit.problems[0] + " (--force to profile anyway)")
    collector = get_collector(args.collector)
    reason = collector.available()
    if reason:
        raise CliError(reason)
    outdir = Path(args.outdir) if args.outdir else \
        Path(f"profoak-{case.stem}-{collector.name}")
    # Collectors run `perf record -o <outdir>` (etc.) with cwd=case.parent
    # but profoak reads the result back from its own cwd; a relative outdir
    # would be written under case.parent and never found again.
    outdir = outdir.resolve()
    if args.modulemap and not args.modulemap.exists():
        raise CliError(f"modulemap file not found: {args.modulemap}")
    if (outdir / "meta.json").exists():
        raise CliError(f"{outdir} already contains a profile; pick a new -o dir")
    outdir.mkdir(parents=True, exist_ok=True)
    result = collector.collect(binary, case, outdir, args.skip)
    (outdir / "stacks.folded").write_text(write_folded(result.profile))
    RunMeta(
        binary=str(binary), binary_sha256=sha256_of(binary),
        platform=sys.platform, collector=collector.name,
        case=str(case), case_name=case.name,
        wall_time_s=result.wall_time_s,
        sample_count=total_samples(result.profile),
        timestamp=datetime.now().isoformat(timespec="seconds"),
        profoak_version=__version__, notes=result.notes,
    ).save(outdir)
    print(f"profile written to {outdir}")
    if not args.no_report:
        generate_report(outdir, ModuleMap.load(args.modulemap))
    return 0


def _cmd_report(args) -> int:
    if args.modulemap and not args.modulemap.exists():
        raise CliError(f"modulemap file not found: {args.modulemap}")
    path = generate_report(Path(args.outdir), ModuleMap.load(args.modulemap),
                           top_n=args.top)
    print(f"html report: {path}")
    return 0


def _cmd_diff(args) -> int:
    if args.modulemap and not args.modulemap.exists():
        raise CliError(f"modulemap file not found: {args.modulemap}")
    path = generate_diff(Path(args.a), Path(args.b),
                         ModuleMap.load(args.modulemap), force=args.force)
    print(f"diff report: {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="profoak",
                                 description="Profile OpenFAST runs per module.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="check a binary is fit for profiling")
    p.add_argument("binary")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=_cmd_check)

    p = sub.add_parser("run", help="profile an OpenFAST case")
    p.add_argument("case")
    p.add_argument("--binary", required=True)
    p.add_argument("--collector", choices=["perf", "vtune", "macos"])
    p.add_argument("--skip", type=float, default=0.0,
                   help="start collection after N wall-clock seconds")
    p.add_argument("-o", "--outdir")
    p.add_argument("--modulemap", type=Path)
    p.add_argument("--force", action="store_true")
    p.add_argument("--no-report", action="store_true")
    p.set_defaults(fn=_cmd_run)

    p = sub.add_parser("report", help="render report for a profile dir")
    p.add_argument("outdir")
    p.add_argument("--modulemap", type=Path)
    p.add_argument("--top", type=int, default=5)
    p.set_defaults(fn=_cmd_report)

    p = sub.add_parser("diff", help="diff two profile dirs (A vs B)")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--modulemap", type=Path)
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=_cmd_diff)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except (CliError, CollectorError, MetaError, DiffError) as e:
        print(f"profoak: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
