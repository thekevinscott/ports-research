"""Exploratory TS/JS function comparison; rejects unsupported binding constructs.

Names/layout are normalized, operators, literal values and binding roles retained.
Not a semantic-equivalence checker, nor the representation used by the Python pilot.
"""
import ast
from functools import cache
from hashlib import sha256
from pathlib import PurePosixPath
import posixpath

from measure_ast.languages import TYPESCRIPT
from measure_ast.tree_edit_distance import tree_edit_distance, tree_size

FUNCTIONS = {"function_declaration", "function_expression", "arrow_function"}
PUNCTUATION = {"(", ")", "{", "}", "[", "]", ",", ";", "."}


def text(node):
    return node.text.decode()


def walk(node):
    yield node
    for child in node.named_children:
        yield from walk(child)


def program_tree(sources):
    definitions, aliases, active, depths = {}, {}, set(), {}
    for path, source in sources.items():
        root = TYPESCRIPT.parsers[".ts"].parse(source.encode()).root_node
        if root.has_error:
            raise ValueError(f"Invalid syntax: {path}")
        for node in root.named_children:
            if node.type == "comment":
                continue
            if node.type == "import_statement":
                module = ast.literal_eval(text(node.child_by_field_name("source")))
                specs = [n for n in walk(node) if n.type == "import_specifier"]
                clause = next((n for n in node.named_children if n.type == "import_clause"), None)
                if clause is None or any(n.type != "named_imports" for n in clause.named_children):
                    raise ValueError("Only relative named function imports are supported")
                if not module.startswith(".") or not specs:
                    raise ValueError("Only relative named function imports are supported")
                base = posixpath.normpath(str(PurePosixPath(path).parent / module))
                target = next((p for p in (base, base + ".ts", base + ".js", base + "/index.ts") if p in sources), None)
                if target is None:
                    raise ValueError(f"Missing imported module: {module}")
                for spec in specs:
                    name = text(spec.child_by_field_name("name"))
                    alias = spec.child_by_field_name("alias")
                    aliases[path, text(alias) if alias else name] = (target, name)
                continue
            if node.type == "export_statement":
                node = node.child_by_field_name("declaration")
            if node is not None and node.type == "lexical_declaration" and len(node.named_children) == 1:
                node = node.named_children[0]
                name, node = node.child_by_field_name("name"), node.child_by_field_name("value")
            else:
                name = node.child_by_field_name("name") if node else None
            if node is None or node.type not in FUNCTIONS or name is None or name.type != "identifier":
                raise ValueError("Only top-level functions and function-valued constants are supported")
            key = (path, text(name))
            if key in definitions:
                raise ValueError("Duplicate function binding")
            definitions[key] = node
    if not definitions:
        raise ValueError("No functions")

    @cache
    def normalize(key):
        if key in active:
            raise ValueError("Recursive function graphs are not yet supported")
        active.add(key)
        node = definitions[key]
        parameters = node.child_by_field_name("parameters")
        parameters = [p for p in parameters.named_children if p.type != "comment"] if parameters else [node.child_by_field_name("parameter")]
        names = []
        for parameter in parameters:
            pattern = parameter.child_by_field_name("pattern") if parameter.type == "required_parameter" else parameter
            if pattern is None or pattern.type != "identifier" or parameter.child_by_field_name("value"):
                raise ValueError("Only plain parameters are supported")
            names.append(text(pattern))
        body = node.child_by_field_name("body")
        local_names = [text(n.child_by_field_name("name")) for n in walk(body) if n.type == "variable_declarator"]
        if len(set(names + local_names)) != len(names + local_names):
            raise ValueError("Shadowed bindings are not yet supported")
        bindings = {name: f"argument:{i}" for i, name in enumerate(names)}
        bindings.update({name: f"local:{i}" for i, name in enumerate(local_names)})
        dependencies = []

        def convert(item):
            if item.type in FUNCTIONS | {"this", "super", "object_pattern", "array_pattern", "type_annotation"}:
                raise ValueError(f"Unsupported construct: {item.type}")
            if item.type == "parenthesized_expression":
                return convert(next(child for child in item.named_children if child.type != "comment"))
            if item.type == "identifier":
                name = text(item)
                if name in bindings:
                    return (bindings[name], ())
                target = aliases.get((key[0], name), (key[0], name))
                if target in definitions:
                    tree = normalize(target)
                    dependencies.append(target)
                    return ("function-ref:" + sha256(repr(tree).encode()).hexdigest(), ())
                if (key[0], name) in aliases:
                    raise ValueError(f"Missing imported function: {name}")
                if name == "arguments":
                    raise ValueError("Implicit arguments binding is not supported")
                return ("external:" + name, ())
            if item.type in {"number", "string"}:
                value = ast.literal_eval(text(item))
                return (item.type + ":" + repr(float(value) if item.type == "number" else value), ())
            if not item.children:
                return (item.type + ":" + text(item), ())
            return (item.type, tuple(convert(child) for child in item.children
                                    if child.type != "comment" and (child.is_named or child.type not in PUNCTUATION)))

        result = convert(body)
        if body.type != "statement_block":
            result = ("statement_block", (("return_statement", (("return:return", ()), result)),))
        asynchronous = any(child.type == "async" for child in node.children)
        result = ("async-function" if asynchronous else "function", ((f"arity:{len(names)}", ()), result))
        depths[key] = 1 + max((depths[dep] for dep in dependencies), default=0)
        active.remove(key)
        return result

    trees = {key: normalize(key) for key in definitions}
    return ("program", tuple(trees[key] for key in sorted(trees, key=lambda key: (depths[key], repr(trees[key])))))


def surface_similarity(a, b):
    left, right = program_tree(a), program_tree(b)
    return 1 - tree_edit_distance(left, right) / max(tree_size(left), tree_size(right))
