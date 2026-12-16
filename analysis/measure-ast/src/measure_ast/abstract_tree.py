from tree_sitter import Node

from measure_ast.languages import LanguageSpec
from measure_ast.tree_edit_distance import LabelTree


def abstract(node: Node, spec: LanguageSpec) -> LabelTree:
    """Named node types plus operator spellings; literals are type-only leaves; comments are dropped."""
    if node.type in spec.literals:
        return (node.type, ())
    # Operators are unnamed tree-sitter children; named_children alone loses them.
    operators = [child.type for index, child in enumerate(node.children)
                 if node.field_name_for_child(index) in {"operator", "operators"}]
    label = node.type + (":" + " ".join(operators) if operators else "")
    return (label, tuple(abstract(child, spec) for child in node.named_children if child.type != "comment"))
