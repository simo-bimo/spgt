"""Safe arithmetic expressions for controller-size-dependent regression bounds."""
import ast
import operator
import re

_TOKEN = re.compile(r'\s*(\d+|k|[+*/^()\-])', re.I)
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
        ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow}


def regression_depth(expression: str, k: int) -> int:
    """Evaluate a nonnegative integer depth at controller size k.

    Supports arithmetic, parentheses, ^ for powers, and implicit multiplication
    (e.g. 2k). No names other than k or function calls are permitted.
    """
    if k < 1:
        raise ValueError('controller size k must be positive')
    tokens = []
    pos = 0
    while pos < len(expression):
        match = _TOKEN.match(expression, pos)
        if match is None:
            if expression[pos:].strip() == '':
                break
            raise ValueError(f'invalid regression depth expression near {expression[pos:]!r}')
        tokens.append(match.group(1).lower())
        pos = match.end()
    if not tokens:
        raise ValueError('regression depth expression must not be empty')
    expanded = []
    for token in tokens:
        if expanded and (expanded[-1].isdigit() or expanded[-1] == 'k' or expanded[-1] == ')') and (token.isdigit() or token == 'k' or token == '('):
            expanded.append('*')
        expanded.append(token)
    try:
        tree = ast.parse(''.join(expanded).replace('^', '**'), mode='eval')
    except SyntaxError as exc:
        raise ValueError('invalid regression depth expression') from exc

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.Name) and node.id == 'k':
            return k
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and (right < 0 or right > 16):
                raise ValueError('exponent must be between 0 and 16')
            if isinstance(node.op, ast.Div):
                if right == 0 or left % right:
                    raise ValueError('regression depth division must be exact')
                return left // right
            result = _OPS[type(node.op)](left, right)
            if abs(result) > 10**9:
                raise ValueError('regression depth exceeds maximum supported value')
            return result
        raise ValueError('unsupported regression depth expression')

    result = evaluate(tree)
    if result < 0:
        raise ValueError('regression depth must be nonnegative')
    return result
