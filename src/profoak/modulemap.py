"""Symbol normalization and OpenFAST module attribution."""
import re
from importlib.resources import files
from pathlib import Path

import yaml

_GFORTRAN = re.compile(r"^_*(?P<mod>\w+?)_mod_(?P<proc>\w+)$")
_IFX = re.compile(r"^_*(?P<mod>\w+?)_mp_(?P<proc>\w+?)_*$")
# GCC clone suffixes (e.g. ".constprop.0", ".isra.1.cold.2") append a `.` to
# the symbol, which the mangling regexes above (anchored on `\w+$`) reject
# outright - strip them before mangling detection runs.
_CLONE_SUFFIX = re.compile(r"(?:\.(?:constprop|isra|part|cold)\.\d+)+$",
                           re.IGNORECASE)


def normalize_symbol(raw: str) -> tuple[str, str | None]:
    s = raw.strip().lower().strip("_") if raw else ""
    s = _CLONE_SUFFIX.sub("", s).strip("_")
    for pat in (_GFORTRAN, _IFX):
        m = pat.match(s)
        if m:
            return m.group("proc").strip("_"), m.group("mod").strip("_")
    return s, None


class ModuleMap:
    def __init__(self, rules: dict):
        self.prefix_rules = rules.get("prefix_rules", [])
        self.fmod_rules = rules.get("fortran_module_rules", [])
        self.lib_rules = [
            (r.get("prefix"), re.compile(r["regex"]) if "regex" in r else None, r["library"])
            for r in rules.get("library_rules", [])
        ]

    @classmethod
    def load(cls, extra: Path | None = None) -> "ModuleMap":
        shipped = yaml.safe_load(files("profoak.data").joinpath("modulemap.yaml").read_text())
        if extra is not None:
            user = yaml.safe_load(Path(extra).read_text()) or {}
            for key in ("prefix_rules", "fortran_module_rules", "library_rules"):
                shipped[key] = user.get(key, []) + shipped.get(key, [])  # user rules first
        return cls(shipped)

    def attribute(self, raw_symbol: str) -> str:
        name, fmod = normalize_symbol(raw_symbol)
        for rule in self.prefix_rules:
            if name.startswith(rule["prefix"]):
                return rule["module"]
        if fmod:
            for rule in self.fmod_rules:
                if fmod.startswith(rule["prefix"]):
                    return rule["module"]
        return "Other"

    def is_library(self, raw_symbol: str) -> str | None:
        name, _ = normalize_symbol(raw_symbol)
        for prefix, regex, library in self.lib_rules:
            if prefix and name.startswith(prefix):
                return library
            if regex and regex.match(name):
                return library
        return None
