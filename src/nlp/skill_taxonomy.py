"""Configurable skill taxonomy loader and regex pattern compiler."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Pattern

from src.config import get_settings


def _compile_alias_pattern(alias: str) -> Pattern[str]:
    escaped = re.escape(alias.strip().lower())
    # Use non-alphanumeric boundaries so tokens like C++, C#, Node.js, CI/CD match accurately
    return re.compile(rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#])", re.IGNORECASE)


@dataclass
class SkillTaxonomy:
    """Compiled skill taxonomy supporting canonical names, aliases, and categories."""

    version: str
    categories: Dict[str, Dict[str, List[str]]] = field(default_factory=dict)
    soft_skills: Dict[str, List[str]] = field(default_factory=dict)
    _tech_patterns: Dict[str, tuple[str, List[Pattern[str]]]] = field(
        default_factory=dict, init=False, repr=False
    )
    _soft_patterns: Dict[str, List[Pattern[str]]] = field(
        default_factory=dict, init=False, repr=False
    )

    def __post_init__(self) -> None:
        for category, skill_map in self.categories.items():
            for canonical, aliases in skill_map.items():
                all_terms = [canonical, *aliases]
                compiled = [_compile_alias_pattern(t) for t in dict.fromkeys(all_terms) if t.strip()]
                self._tech_patterns[canonical] = (category, compiled)

        for canonical, aliases in self.soft_skills.items():
            all_terms = [canonical, *aliases]
            self._soft_patterns[canonical] = [
                _compile_alias_pattern(t) for t in dict.fromkeys(all_terms) if t.strip()
            ]

    @property
    def tech_patterns(self) -> Dict[str, tuple[str, List[Pattern[str]]]]:
        return self._tech_patterns

    @property
    def soft_patterns(self) -> Dict[str, List[Pattern[str]]]:
        return self._soft_patterns

    def category_of(self, skill: str) -> str:
        entry = self._tech_patterns.get(skill)
        return entry[0] if entry else "other"


@lru_cache(maxsize=4)
def load_taxonomy(path: str | Path | None = None) -> SkillTaxonomy:
    """Load and cache the skill taxonomy JSON file."""
    taxonomy_path = Path(path) if path else get_settings().taxonomy_path
    with taxonomy_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return SkillTaxonomy(
        version=data.get("version", "1.0.0"),
        categories=data.get("categories", {}),
        soft_skills=data.get("soft_skills", {}),
    )
