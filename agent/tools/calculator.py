"""Safe calculator: AST walk + whitelist. eval() kabhi nahi.

Idea: expression ko code ki tarah CHALAANE ke bajaye tree me todte hain (ast.parse)
aur sirf wahi nodes allow karte hain jinhe hum jaante hain (numbers + math operators).
Baaki sab (function call, attribute, string, list...) reject.
"""
import ast
import operator

from langchain_core.tools import tool

MAX_EXPR_LEN = 200        # lamba / deeply nested input rok do
MAX_EXPONENT = 1000       # 9**9**9 jaisa DoS rokne ke liye
MAX_RESULT_BITS = 10_000  # int power ka result itna bada nahi hone denge

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _check_pow(base, exp) -> None:
    if abs(exp) > MAX_EXPONENT:
        raise ValueError("exponent too large")
    if isinstance(base, int) and isinstance(exp, int) and exp > 0:
        if base.bit_length() * exp > MAX_RESULT_BITS:
            raise ValueError("result too large")


def _eval(node):
    if isinstance(node, ast.Constant):
        # type() se exact check: True/False bhi int hote hain, unhe allow nahi karna
        if type(node.value) in (int, float):
            return node.value
        raise ValueError("only numbers are allowed")

    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow):
            _check_pow(left, right)
        result = _BIN_OPS[type(node.op)](left, right)
        if isinstance(result, complex):  # (-8) ** 0.5 complex deta hai
            raise ValueError("complex results are not supported")
        return result

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))

    raise ValueError("unsupported expression")


def safe_eval(expression: str):
    """Pure function (tool decorator ke bina) taaki alag se test ho sake."""
    if len(expression) > MAX_EXPR_LEN:
        raise ValueError("expression too long")
    tree = ast.parse(expression.strip(), mode="eval")
    return _eval(tree.body)


@tool
def calculator(expression: str) -> str:
    """Calculate a math expression with numbers, parentheses and the operators
    + - * / // % ** (for example: "(23 * 47) ** 2"). Numbers only, no functions or variables."""
    try:
        return str(safe_eval(expression))
    except ZeroDivisionError:
        return "Calculation error: division by zero"
    except Exception as e:
        return f"Calculation error: {e}"