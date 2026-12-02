"""Make one AST-checked expression change at a time. Positions are UTF-8 byte offsets."""
import ast
import copy
import hashlib
import random


REPLACEMENTS = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
    ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
    ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Add: ast.Sub, ast.Sub: ast.Add,
    ast.Mult: ast.Add, ast.Div: ast.Mult, ast.FloorDiv: ast.Mult, ast.Mod: ast.Add,
    ast.And: ast.Or, ast.Or: ast.And,
}


def alternatives(node):
    if isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            if type(op) in REPLACEMENTS:
                alt = copy.deepcopy(node)
                alt.ops[i] = REPLACEMENTS[type(op)]()
                yield "comparison", node, alt
    elif isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in REPLACEMENTS:
        if isinstance(node, ast.BoolOp) and len(node.values) != 2:
            return
        alt = copy.deepcopy(node)
        alt.op = REPLACEMENTS[type(node.op)]()
        yield "boolean" if isinstance(node, ast.BoolOp) else "arithmetic", node, alt
    elif isinstance(node, ast.Return) and isinstance(node.value, ast.Constant):
        old = node.value.value
        if type(old) is bool:
            new = not old
        elif type(old) in (float, int):
            new = 0 if old else 1
        elif type(old) is str:
            new = "" if old else "x"
        elif old is None:
            new = False
        else:
            return
        yield "return_constant", node.value, ast.Constant(value=new)


def sites(filename, source):
    tree = ast.parse(source)
    lines = source.encode().splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    for node in ast.walk(tree):
        for kind, old, new in alternatives(node):
            start = offsets[old.lineno - 1] + old.col_offset
            end = offsets[old.end_lineno - 1] + old.end_col_offset
            replacement = "(" + ast.unparse(new) + ")"
            identity = f"{filename}:{start}:{end}:{replacement}"
            yield dict(file=filename, line=old.lineno, start=start, end=end,
                       replacement=replacement, operator=kind,
                       site_id=hashlib.sha256(identity.encode()).hexdigest()[:16])


def apply(source, site):
    raw = source.encode()
    new = raw[:site["start"]] + site["replacement"].encode() + raw[site["end"]:]
    return new.decode()


def sample(candidates, limit=60):
    ordered = sorted(candidates, key=lambda c: c["site_id"])
    random.Random(2018).shuffle(ordered)
    return ordered[:limit]
