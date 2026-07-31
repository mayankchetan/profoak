"""Module self-time rollup with library caller-crediting (spec section 5)."""
from dataclasses import dataclass, field

from .folded import FoldedProfile
from .modulemap import ModuleMap, normalize_symbol


@dataclass
class ModuleEntry:
    self_samples: int = 0
    routines: dict[str, int] = field(default_factory=dict)
    libraries: dict[str, int] = field(default_factory=dict)


@dataclass
class Rollup:
    total_samples: int
    modules: dict[str, ModuleEntry]

    def sorted_modules(self) -> list[tuple[str, "ModuleEntry"]]:
        return sorted(self.modules.items(), key=lambda kv: -kv[1].self_samples)


def build_rollup(profile: FoldedProfile, mmap: ModuleMap) -> Rollup:
    modules: dict[str, ModuleEntry] = {}
    for stack, count in profile.items():
        leaf_lib = mmap.is_library(stack[-1])
        owner_frame = None
        if leaf_lib is None:
            owner_frame = stack[-1]
        else:
            for frame in reversed(stack[:-1]):
                if mmap.is_library(frame) is None:
                    owner_frame = frame
                    break
        module = mmap.attribute(owner_frame) if owner_frame else "Other"
        entry = modules.setdefault(module, ModuleEntry())
        entry.self_samples += count
        if leaf_lib is not None:
            entry.libraries[leaf_lib] = entry.libraries.get(leaf_lib, 0) + count
        else:
            routine, _ = normalize_symbol(stack[-1])
            entry.routines[routine] = entry.routines.get(routine, 0) + count
    return Rollup(total_samples=sum(profile.values()), modules=modules)
