import pytest

from agent.tools.calculator import calculator, safe_eval


@pytest.mark.parametrize(
    "expr,expected",
    [
        ("2+3*4", 14),
        ("(23 * 47) ** 2", 1168561),
        ("7 // 2", 3),
        ("7 % 3", 1),
        ("10 / 4", 2.5),
        ("-5 + 2", -3),
        ("2 ** -1", 0.5),
    ],
)
def test_valid_expressions(expr, expected):
    assert safe_eval(expr) == expected


@pytest.mark.parametrize(
    "expr",
    [
        "__import__('os').system('echo hi')",  # function call
        "().__class__.__bases__",              # attribute access
        "[1, 2, 3]",                           # list
        "'a' * 3",                             # string
        "1 if True else 2",                    # conditional
        "True + 1",                            # bool int nahi maana jayega
        "2 ^ 3",                               # BitXor allowed nahi
        "9 ** 9 ** 9",                         # DoS
        "2 ** 5000",                           # exponent cap
        "(-8) ** 0.5",                         # complex
        "1 / 0",                               # zero division
        "1+" * 150 + "1",                      # bahut lamba
    ],
)
def test_rejected_expressions(expr):
    with pytest.raises(Exception):
        safe_eval(expr)


def test_tool_returns_error_string_not_exception():
    out = calculator.invoke({"expression": "__import__('os')"})
    assert out.startswith("Calculation error")


def test_tool_happy_path():
    assert calculator.invoke({"expression": "6 * 7"}) == "42"