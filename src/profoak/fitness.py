"""Binary fitness check (spec section 8).

v1 verifies symbol presence only. Frame-pointer and optimization-level
detection from a compiled binary is unreliable across compilers, so the
build recipes in docs/building.md carry the flag guidance instead.
"""
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FitnessResult:
    ok: bool
    problems: list[str] = field(default_factory=list)


def check_binary(path: Path, _run=subprocess.run) -> FitnessResult:
    path = Path(path)
    if not path.exists():
        return FitnessResult(False, [f"{path} does not exist"])
    if not os.access(path, os.X_OK):
        return FitnessResult(False, [f"{path} is not executable (chmod +x?)"])
    proc = _run(["nm", str(path)], capture_output=True, text=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return FitnessResult(False, [
            "symbol table is empty - binary looks stripped; rebuild without "
            "stripping and keep -g (see docs/building.md)"])
    if "fast_" not in proc.stdout.lower():
        return FitnessResult(False, [
            "no OpenFAST symbols found (no fast_* in nm output) - is this an "
            "OpenFAST binary built with symbols? rebuild with -g "
            "(see docs/building.md)"])
    return FitnessResult(True)
