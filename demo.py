"""Run the real similarity helper without loading browser automation."""
import ast
import difflib
from pathlib import Path

def similarity(left, right):
    tree = ast.parse(Path(__file__).with_name("test2.py").read_text())
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "calculate_similarity_improved")
    scope = {"difflib": difflib}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "test2.py", "exec"), scope)
    return scope[function.name](left, right)

if __name__ == "__main__":
    expected = "Students preserve history through careful transcription."
    assert similarity(expected, expected) == 1.0
    assert similarity(expected, "Completely different text") < 0.5
    print("Offline comparison passed. No browser or external review actions.")
