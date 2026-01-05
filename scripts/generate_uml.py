"""
Generate a simple UML class diagram (Mermaid format) from key project modules.

Outputs:
  - docs/uml.mmd       Mermaid class diagram you can paste into Mermaid live editor

Usage:
  - Run: python scripts/generate_uml.py

Notes:
  - Best-effort AST parser: extracts classes, base classes, and method names.
  - Targets Integrated_code.py and main_int.py by default.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path
from typing import Dict, List, Set, Tuple


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TARGET_FILES = [
    PROJECT_ROOT / 'Integrated_code.py',
    PROJECT_ROOT / 'main_int.py',
]
OUTPUT_DIR = PROJECT_ROOT / 'docs'
OUTPUT_FILE = OUTPUT_DIR / 'uml.mmd'


class ClassInfo:
    def __init__(self, name: str, bases: List[str]):
        self.name = name
        self.bases = bases
        self.methods: Set[str] = set()
        self.attrs: Set[str] = set()


def parse_file(path: Path) -> Dict[str, ClassInfo]:
    text = path.read_text(encoding='utf-8')
    tree = ast.parse(text, filename=str(path))
    classes: Dict[str, ClassInfo] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = []
            for b in node.bases:
                try:
                    if isinstance(b, ast.Name):
                        bases.append(b.id)
                    elif isinstance(b, ast.Attribute):
                        # e.g., mesa.Agent
                        parts = []
                        cur = b
                        while isinstance(cur, ast.Attribute):
                            parts.append(cur.attr)
                            cur = cur.value
                        if isinstance(cur, ast.Name):
                            parts.append(cur.id)
                        bases.append('.'.join(reversed(parts)))
                    else:
                        bases.append(ast.unparse(b))  # Python 3.9+
                except Exception:
                    pass

            ci = ClassInfo(node.name, bases)
            # Collect methods and attributes
            for body_item in node.body:
                if isinstance(body_item, ast.FunctionDef):
                    ci.methods.add(body_item.name)
                elif isinstance(body_item, ast.AnnAssign):
                    # class var with annotation
                    target = getattr(body_item.target, 'id', None)
                    if target:
                        ci.attrs.add(target)
                elif isinstance(body_item, ast.Assign):
                    for t in body_item.targets:
                        if isinstance(t, ast.Name):
                            ci.attrs.add(t.id)
            classes[ci.name] = ci
    return classes


def render_mermaid(mod_classes: Dict[str, Dict[str, ClassInfo]]) -> str:
    lines: List[str] = ['classDiagram']

    # Helper: sanitize to a Mermaid-safe identifier
    def sanitize(name: str) -> str:
        import re
        safe = re.sub(r"[^A-Za-z0-9_]", "_", name)
        if not safe or safe[0].isdigit():
            safe = "C_" + safe
        return safe

    # Build alias map for all known classes (fqname -> alias)
    alias_map: Dict[str, str] = {}
    used: Set[str] = set()

    def unique_alias(base: str) -> str:
        alias = sanitize(base)
        if alias not in used:
            used.add(alias)
            return alias
        i = 2
        while f"{alias}_{i}" in used:
            i += 1
        alias_i = f"{alias}_{i}"
        used.add(alias_i)
        return alias_i

    for mod, classes in mod_classes.items():
        for c in classes.values():
            fqname = f"{mod}.{c.name}"
            alias_map[fqname] = unique_alias(fqname)

    # Emit class blocks using safe aliases (labels via comments to avoid quoted ids)
    for mod, classes in mod_classes.items():
        for c in classes.values():
            fqname = f"{mod}.{c.name}"
            alias = alias_map[fqname]
            # Add a comment with the original fully qualified name for readability
            lines.append(f'%% {fqname}')
            lines.append(f'class {alias} {{')
            for a in sorted(c.attrs):
                lines.append(f"  +{a}")
            for m in sorted(c.methods):
                lines.append(f"  +{m}()")
            lines.append("}")

    # Inheritance relations using aliases
    for mod, classes in mod_classes.items():
        for c in classes.values():
            child_fq = f"{mod}.{c.name}"
            child_alias = alias_map[child_fq]
            for base in c.bases:
                # Try to link to fqname if base is defined in these modules
                found_fq = None
                for mod2, classes2 in mod_classes.items():
                    if base in classes2:
                        found_fq = f"{mod2}.{base}"
                        break
                if found_fq and found_fq in alias_map:
                    parent_id = alias_map[found_fq]
                else:
                    # external base: just sanitize the name as an id
                    parent_id = sanitize(base)
                lines.append(f"{child_alias} --|> {parent_id}")
    return "\n".join(lines)


def main():
    mod_classes: Dict[str, Dict[str, ClassInfo]] = {}
    for path in TARGET_FILES:
        if not path.exists():
            continue
        mod_name = path.stem
        mod_classes[mod_name] = parse_file(path)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    content = render_mermaid(mod_classes)
    OUTPUT_FILE.write_text(content, encoding='utf-8')
    print(f"Wrote Mermaid UML diagram to: {OUTPUT_FILE}")
    print("Open https://mermaid.live and paste the file content to visualize.")


if __name__ == '__main__':
    main()
