"""No module of the integration may use a name it never defines.

A missing import only fails when the code runs; in 1.10.0 a forgotten
``CONF_FAVORITES_COPY`` import made every entry fail to set up, and no test
ran the setup. This test compiles each module and lists global names that are
neither defined, imported nor builtin.
"""

from __future__ import annotations

import ast
import builtins
from pathlib import Path

PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


def _defined(tree: ast.AST) -> set[str]:
    names: set[str] = set(dir(builtins)) | {"__file__", "__name__"}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
            if not isinstance(node, ast.ClassDef):
                a = node.args
                for arg in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
                    if arg:
                        names.add(arg.arg)
        elif isinstance(node, ast.Lambda):
            a = node.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
                if arg:
                    names.add(arg.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.alias):
            pass
    return names


def test_every_name_used_is_defined_somewhere():
    problems = []
    for path in sorted(PKG.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        defined = _defined(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                if node.id not in defined:
                    problems.append(f"{path.name}:{node.lineno} {node.id}")
    assert not problems, "undefined names: " + ", ".join(problems)
