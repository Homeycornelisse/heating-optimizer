"""The calculation core must stay platform independent (Homey-ready)."""

import ast
from pathlib import Path

CORE = Path(__file__).resolve().parents[2] / "custom_components" / "heating_optimizer" / "heating_core"
ALLOWED_TOP = {
    "__future__", "bisect", "collections", "csv", "dataclasses", "datetime", "enum",
    "io", "json", "math", "re", "statistics", "typing",
}


def test_core_imports_only_stdlib():
    offenders = []
    for path in CORE.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module or ""]
            else:
                continue
            for name in names:
                if name.split(".")[0] not in ALLOWED_TOP:
                    offenders.append(f"{path.name}: {name}")
    assert not offenders, offenders
