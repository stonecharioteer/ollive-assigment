#!/usr/bin/env python3
"""Check that public functions and classes in Python files have docstrings."""

import ast
import sys
from pathlib import Path


def has_docstring(node: ast.AST) -> bool:
    """Check if an AST node has a docstring."""
    return ast.get_docstring(node) is not None


def check_file(filepath: Path) -> list[str]:
    """Check a single Python file for missing docstrings."""
    errors = []
    content = filepath.read_text(encoding="utf-8")

    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        errors.append(f"{filepath}: syntax error - {e}")
        return errors

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Skip private functions and test functions
            if node.name.startswith("_") or node.name.startswith("test_"):
                continue
            # Skip if inside a test class
            if any(
                isinstance(parent, ast.ClassDef) and parent.name.startswith("Test")
                for parent in ast.walk(tree)
            ):
                continue
            if not has_docstring(node):
                errors.append(
                    f"{filepath}:{node.lineno}: function '{node.name}' missing docstring"
                )

        elif isinstance(node, ast.ClassDef):
            # Skip private classes and test classes
            if node.name.startswith("_") or node.name.startswith("Test"):
                continue
            if not has_docstring(node):
                errors.append(
                    f"{filepath}:{node.lineno}: class '{node.name}' missing docstring"
                )

    return errors


def main():
    all_errors = []
    for filepath in sys.argv[1:]:
        path = Path(filepath)
        if path.suffix == ".py":
            all_errors.extend(check_file(path))

    if all_errors:
        print("Missing docstrings found:")
        for error in all_errors:
            print(f"  {error}")
        sys.exit(1)
    else:
        print("All functions and classes have docstrings.")
        sys.exit(0)


if __name__ == "__main__":
    main()
