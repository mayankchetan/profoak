"""Split a profile into Init and Time-marching phases (spec section 6)."""
from .folded import FoldedProfile
from .modulemap import normalize_symbol

INIT_MARKERS = ("fast_initializeall", "fast_solution0", "fast_initoutput")


def _is_init_stack(stack: tuple[str, ...]) -> bool:
    names = [normalize_symbol(f)[0] for f in stack]
    if any(n.startswith(INIT_MARKERS) for n in names):
        return True
    has_glue = any(n.startswith("fast_") for n in names)
    return has_glue and any(n.endswith("_init") for n in names)


def split_phases(profile: FoldedProfile) -> dict[str, FoldedProfile]:
    out: dict[str, FoldedProfile] = {"init": {}, "march": {}}
    for stack, count in profile.items():
        out["init" if _is_init_stack(stack) else "march"][stack] = count
    return out
