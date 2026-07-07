"""Discover and load all levels from subdirectories."""


import importlib
import re
from pathlib import Path

import yaml

from levels.base import BaseLevel, Hint, LevelMeta


def _parse_level_yml(path: Path) -> LevelMeta:
    with open(path) as f:
        data = yaml.safe_load(f)
    hints = [
        Hint(content=h["content"], cost=h.get("cost", 0))
        for h in data.get("hints", [])
    ]
    return LevelMeta(
        number=data["number"],
        name=data["name"],
        slug=data["slug"],
        category=data["category"],
        difficulty=data["difficulty"],
        description=data["description"],
        goal=data["goal"],
        flag_format=data["flag_format"],
        flag_count=data["flag_count"],
        hints=hints,
        prerequisites=data.get("prerequisites", []),
    )


def load_levels(levels_dir: Path | None = None) -> dict[int, BaseLevel]:
    """Scan levels/ for level_NN_* dirs, load level.yml + config.py."""
    if levels_dir is None:
        levels_dir = Path(__file__).parent

    levels: dict[int, BaseLevel] = {}
    pattern = re.compile(r"^level_(\d+)_")

    for subdir in sorted(levels_dir.iterdir()):
        if not subdir.is_dir():
            continue
        match = pattern.match(subdir.name)
        if not match:
            continue

        yml_path = subdir / "level.yml"
        if not yml_path.exists():
            continue

        level_num = int(match.group(1))
        meta = _parse_level_yml(yml_path)

        # Import config.py from the level directory
        module_name = f"levels.{subdir.name}.config"
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue

        # Find the Level class (subclass of BaseLevel)
        level_class = None
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, BaseLevel)
                and attr is not BaseLevel
            ):
                level_class = attr
                break

        if level_class is None:
            continue

        level_instance = level_class()
        level_instance.meta = meta
        levels[level_num] = level_instance

    return levels
