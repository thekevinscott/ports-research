import pytest

from measure_ast.surface_similarity import surface_similarity

ADD = "function add(a, b) { return a + b; }"


@pytest.mark.parametrize("equivalent", [
    "const adder = (first_num, second_num) => first_num + second_num;",
    "const adder = (first_num, second_num) => { return first_num + second_num; };",
    "function sum(left, right) { /* explanation */ return (left + right); }",
    "function sum(/* first */ left, right) { return (/* sum */ left + right); }",
    "const adder = function (left, right) { return left + right; };",
])
def test_surface_syntax_and_renaming_score_exactly_one(equivalent):
    assert surface_similarity({"add.ts": ADD}, {"renamed.ts": equivalent}) == 1


def test_file_split_and_import_aliases_preserve_similarity():
    one = {"all.ts": ADD + " function twice(x) { return add(x, x); }"}
    split = {"lib/math.ts": "export function combine(first, second) { return first + second; }",
             "use.ts": "import { combine as sum } from './lib/math'; const double = value => sum(value, value);"}
    assert surface_similarity(one, split) == 1
    assert surface_similarity(split, one) == 1


def test_reordering_independent_functions_and_files_preserves_similarity():
    a = "function inc(x) { return x + 1; }"
    b = "function square(y) { return y * y; }"
    assert surface_similarity({"all.ts": a + b}, {"z.ts": b, "a.ts": a}) == 1


@pytest.mark.parametrize("before,after", [
    ("a < b", "a <= b"), ("a || b", "a ?? b"), ("a++", "++a"), ("a == b", "a === b"), ("a + b", "a - b"),
    ("a && b", "a || b"), ("a * 1", "a * -1"), ("a + 1", "a + 2"),
    ("a - b", "b - a"), ("a + b", "a + a"), ("a ? b : 0", "b ? a : 0"),
    ("Math.min(a, b)", "Math.max(a, b)"), ("a.foo", "a.bar"), ("a + 'x'", "a + 'y'"), ("a < b", "!(a < b)"),
])
def test_meaningful_expression_changes_score_below_one(before, after):
    a = {"a.ts": f"function f(a, b) {{ return {before}; }}"}
    b = {"a.ts": f"function f(a, b) {{ return {after}; }}"}
    assert surface_similarity(a, b) < 1


def test_changing_which_internal_function_is_called_is_detected():
    helpers = "function plus(x) { return x + 1; } function minus(x) { return x - 1; }"
    a = {"a.ts": helpers + " function main(x) { return plus(x); }"}
    b = {"a.ts": helpers + " function main(x) { return minus(x); }"}
    assert surface_similarity(a, b) < 1


def test_same_named_functions_in_different_modules_keep_their_bindings():
    common = {"plus.ts": "export function f(x) { return x + 1; }", "minus.ts": "export function f(x) { return x - 1; }"}
    a = common | {"main.ts": "import { f } from './plus'; function main(x) { return f(x); }"}
    b = common | {"main.ts": "import { f } from './minus'; function main(x) { return f(x); }"}
    assert surface_similarity(a, b) < 1


@pytest.mark.parametrize("source", ["function broken(", "const f = x => this.value + x;", "const f = ({x}) => x;", "function f(x) { return f(x); }", "function f(x = 1) { return x; }", "function f(x) { const x = 1; return x; }"])
def test_unsupported_or_invalid_syntax_is_rejected_not_silently_equated(source):
    with pytest.raises(ValueError):
        surface_similarity({"a.ts": source}, {"b.ts": source})


def test_local_variable_renaming_preserves_binding_roles():
    a = {"a.ts": "function f(a) { const b = a + 1; return b; }"}
    b = {"b.ts": "const renamed = value => { const result = value + 1; return result; };"}
    assert surface_similarity(a, b) == 1
