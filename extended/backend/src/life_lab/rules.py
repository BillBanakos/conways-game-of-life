"""Generalized cellular automata rule parser and presets.

Supports:
- Standard Life-like B/S notation: e.g. ``B3/S23``, ``B36/S23``, ``23/3`` (S/B legacy form)
- Generations multi-state rules: e.g. ``G3/B2/S`` (Brian's Brain), ``G4/B2/S345`` (Star Wars)
- Wireworld (ECE digital logic): ``WIREWORLD``
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class RuleFamily(str, Enum):
    LIFE_LIKE = "life_like"
    GENERATIONS = "generations"
    WIREWORLD = "wireworld"


@dataclass(frozen=True)
class RuleSpec:
    """Parsed, validated cellular automaton rule specification."""

    name: str
    notation: str
    family: RuleFamily
    birth: frozenset[int] = frozenset({3})
    survive: frozenset[int] = frozenset({2, 3})
    states: int = 2
    description: str = ""

    @property
    def is_binary(self) -> bool:
        return self.family == RuleFamily.LIFE_LIKE and self.states == 2

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "notation": self.notation,
            "family": self.family.value,
            "birth": sorted(self.birth),
            "survive": sorted(self.survive),
            "states": self.states,
            "description": self.description,
        }


RULE_PRESETS: dict[str, RuleSpec] = {
    "B3/S23": RuleSpec(
        name="Conway's Game of Life",
        notation="B3/S23",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({3}),
        survive=frozenset({2, 3}),
        states=2,
        description="Classic Turing-complete automaton by John Horton Conway (1970).",
    ),
    "B36/S23": RuleSpec(
        name="HighLife",
        notation="B36/S23",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({3, 6}),
        survive=frozenset({2, 3}),
        states=2,
        description="Life-like rule featuring a small self-replicating Replicator pattern.",
    ),
    "B2/S": RuleSpec(
        name="Seeds",
        notation="B2/S",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({2}),
        survive=frozenset(),
        states=2,
        description="Explosive chaotic automaton where every living cell dies after one tick.",
    ),
    "B3678/S34678": RuleSpec(
        name="Day & Night",
        notation="B3678/S34678",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({3, 6, 7, 8}),
        survive=frozenset({3, 4, 6, 7, 8}),
        states=2,
        description="Symmetric rule whose dead and alive states obey identical physics.",
    ),
    "B3/S12345": RuleSpec(
        name="Maze",
        notation="B3/S12345",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({3}),
        survive=frozenset({1, 2, 3, 4, 5}),
        states=2,
        description="Crystallizes random noise into intricate maze-like corridors.",
    ),
    "B35678/S5678": RuleSpec(
        name="Diamoeba",
        notation="B35678/S5678",
        family=RuleFamily.LIFE_LIKE,
        birth=frozenset({3, 5, 6, 7, 8}),
        survive=frozenset({5, 6, 7, 8}),
        states=2,
        description="Forms large diamond-shaped amoeba structures with chaotic boundaries.",
    ),
    "G3/B2/S": RuleSpec(
        name="Brian's Brain",
        notation="G3/B2/S",
        family=RuleFamily.GENERATIONS,
        birth=frozenset({2}),
        survive=frozenset(),
        states=3,
        description="3-state Generations automaton (Alive -> Dying -> Dead) full of gliders.",
    ),
    "G4/B2/S345": RuleSpec(
        name="Star Wars",
        notation="G4/B2/S345",
        family=RuleFamily.GENERATIONS,
        birth=frozenset({2}),
        survive=frozenset({3, 4, 5}),
        states=4,
        description="4-state Generations automaton producing glowing spacecraft trails.",
    ),
    "WIREWORLD": RuleSpec(
        name="Wireworld (ECE Logic)",
        notation="WIREWORLD",
        family=RuleFamily.WIREWORLD,
        birth=frozenset(),
        survive=frozenset(),
        states=4,
        description="Turing-complete 4-state digital electronics automaton for simulating logic gates and clocks.",
    ),
}

_BS_RE = re.compile(r"^B([0-8]*)/S([0-8]*)$", re.IGNORECASE)
_SB_LEGACY_RE = re.compile(r"^([0-8]*)/([0-8]*)$")
_GEN_RE = re.compile(r"^G(\d+)/B([0-8]*)/S([0-8]*)$", re.IGNORECASE)
_GEN_SHORT_RE = re.compile(r"^([0-8]*)/([0-8]*)/(\d+)$")


def _parse_digits(text: str) -> frozenset[int]:
    return frozenset(int(ch) for ch in text)


def parse_rule(spec: str | RuleSpec) -> RuleSpec:
    """Parse a rule string (or return an existing RuleSpec).

    Accepted forms:
    - Preset names or canonical notations (``B3/S23``, ``WIREWORLD``, ``G3/B2/S``)
    - Standard B/S notation: ``B36/S23``
    - Legacy S/B notation: ``23/3`` (interpreted as Survive/Birth)
    - Generations notation: ``G4/B2/S345`` or ``345/2/4`` (S/B/C)
    """
    if isinstance(spec, RuleSpec):
        return spec

    raw = spec.strip()
    if not raw:
        raise ValueError("Rule string cannot be empty.")

    upper = raw.upper()
    if upper in RULE_PRESETS:
        return RULE_PRESETS[upper]

    # Lookup by human-readable preset name
    for preset in RULE_PRESETS.values():
        if preset.name.lower() == raw.lower():
            return preset

    if upper in {"WIREWORLD", "WW"}:
        return RULE_PRESETS["WIREWORLD"]

    m = _GEN_RE.match(raw)
    if m:
        states = int(m.group(1))
        if states < 3 or states > 64:
            raise ValueError("Generations state count must be between 3 and 64.")
        b = _parse_digits(m.group(2))
        s = _parse_digits(m.group(3))
        canonical = f"G{states}/B{''.join(str(x) for x in sorted(b))}/S{''.join(str(x) for x in sorted(s))}"
        if canonical in RULE_PRESETS:
            return RULE_PRESETS[canonical]
        return RuleSpec(
            name=f"Custom Generations ({canonical})",
            notation=canonical,
            family=RuleFamily.GENERATIONS,
            birth=b,
            survive=s,
            states=states,
            description="Custom multi-state Generations rule.",
        )

    m = _GEN_SHORT_RE.match(raw)
    if m:
        s = _parse_digits(m.group(1))
        b = _parse_digits(m.group(2))
        states = int(m.group(3))
        if states < 3 or states > 64:
            raise ValueError("Generations state count must be between 3 and 64.")
        canonical = f"G{states}/B{''.join(str(x) for x in sorted(b))}/S{''.join(str(x) for x in sorted(s))}"
        return RULE_PRESETS.get(
            canonical,
            RuleSpec(
                name=f"Custom Generations ({canonical})",
                notation=canonical,
                family=RuleFamily.GENERATIONS,
                birth=b,
                survive=s,
                states=states,
                description="Custom multi-state Generations rule.",
            ),
        )

    m = _BS_RE.match(raw)
    if m:
        b = _parse_digits(m.group(1))
        s = _parse_digits(m.group(2))
        canonical = f"B{''.join(str(x) for x in sorted(b))}/S{''.join(str(x) for x in sorted(s))}"
        return RULE_PRESETS.get(
            canonical,
            RuleSpec(
                name=f"Custom Life-like ({canonical})",
                notation=canonical,
                family=RuleFamily.LIFE_LIKE,
                birth=b,
                survive=s,
                states=2,
                description="Custom Life-like B/S rule.",
            ),
        )

    m = _SB_LEGACY_RE.match(raw)
    if m:
        s = _parse_digits(m.group(1))
        b = _parse_digits(m.group(2))
        canonical = f"B{''.join(str(x) for x in sorted(b))}/S{''.join(str(x) for x in sorted(s))}"
        return RULE_PRESETS.get(
            canonical,
            RuleSpec(
                name=f"Custom Life-like ({canonical})",
                notation=canonical,
                family=RuleFamily.LIFE_LIKE,
                birth=b,
                survive=s,
                states=2,
                description="Custom Life-like B/S rule.",
            ),
        )

    raise ValueError(
        f"Unrecognized rule specification: {spec!r}. "
        "Expected B/S (e.g. 'B3/S23'), Generations (e.g. 'G3/B2/S'), or 'WIREWORLD'."
    )


def list_rule_presets() -> list[RuleSpec]:
    """Return all built-in rule presets."""
    return list(RULE_PRESETS.values())
