import ast
import operator
import math


OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "log": math.log,
    "abs": abs,
    "round": round,
}


def validate_number(value):
    if type(value) not in (int, float):
        raise ValueError("Only numbers are allowed")

    if abs(value) > 10**100:
        raise ValueError("Number too large")

    if not math.isfinite(value):
        raise ValueError("Invalid number")

    return value


def evaluate(node):

    if isinstance(node, ast.Constant):
        return validate_number(node.value)

    if isinstance(node, ast.BinOp):
        op = type(node.op)

        if op not in OPERATORS:
            raise ValueError("Operator not allowed")

        left = evaluate(node.left)
        right = evaluate(node.right)

        if op == ast.Pow and abs(right) > 100:
            raise ValueError("Exponent too large")

        return validate_number(
            OPERATORS[op](left, right)
        )

    if isinstance(node, ast.UnaryOp):
        op = type(node.op)

        if op not in (ast.USub, ast.UAdd):
            raise ValueError("Operator not allowed")

        return validate_number(
            OPERATORS[op](evaluate(node.operand))
        )

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Invalid function")

        name = node.func.id

        if name not in FUNCTIONS:
            raise ValueError("Function not allowed")

        if node.keywords or len(node.args) > 2:
            raise ValueError("Invalid arguments")

        args = [evaluate(arg) for arg in node.args]

        return validate_number(FUNCTIONS[name](*args))

    raise ValueError("Expression not allowed")


def safe_calculate(expression: str):

    if len(expression) > 200:
        raise ValueError("Expression too long")

    tree = ast.parse(expression, mode="eval")

    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("Expression too complex")

    return evaluate(tree.body)