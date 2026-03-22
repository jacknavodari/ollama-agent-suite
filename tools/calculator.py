"""
Calculator Tool — safe math expression evaluator.
Supports: +, -, *, /, ** (power), sqrt, abs, round, %
"""
import ast
import math
import operator
from tools.base_tool import BaseTool


# Safe operators and functions allowed in expressions
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Mod: operator.mod,
}

_SAFE_FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "log": math.log10,
    "ln": math.log,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "pi": math.pi,
    "e": math.e,
}


def _safe_eval(node):
    """Recursively evaluate an AST node safely."""
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Unsupported constant: {node.value}")
    elif isinstance(node, ast.BinOp):
        op = _OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {node.op}")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return op(left, right)
    elif isinstance(node, ast.UnaryOp):
        op = _OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported unary operator: {node.op}")
        return op(_safe_eval(node.operand))
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only named functions are allowed")
        func_name = node.func.id
        func = _SAFE_FUNCTIONS.get(func_name)
        if func is None:
            raise ValueError(f"Unknown function: {func_name}")
        args = [_safe_eval(a) for a in node.args]
        return func(*args)
    elif isinstance(node, ast.Name):
        # Allow pi and e as names
        val = _SAFE_FUNCTIONS.get(node.id)
        if val is not None and isinstance(val, float):
            return val
        raise ValueError(f"Unknown name: {node.id}")
    else:
        raise ValueError(f"Unsupported expression type: {type(node).__name__}")


def calculate(expression: str) -> str:
    """Evaluate a math expression and return the result as a string."""
    # Clean up natural language
    expression = expression.lower().strip()
    expression = expression.replace("^", "**")
    expression = expression.replace("x", "*")
    expression = expression.replace("×", "*")
    expression = expression.replace("÷", "/")
    expression = expression.replace(",", "")

    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree.body)

        # Format result nicely
        if isinstance(result, float):
            if result == int(result):
                return str(int(result))
            return f"{result:.10g}"
        return str(result)
    except ZeroDivisionError:
        return "Error: Division by zero"
    except Exception as e:
        return f"Error: Could not calculate '{expression}' — {e}"


class CalculatorTool(BaseTool):
    name = "calculator"
    description = (
        "Performs mathematical calculations. Use for any arithmetic, "
        "algebra, or math expressions. Supports +, -, *, /, power (**), "
        "sqrt(), abs(), round(), sin(), cos(), tan(), log(), pi, e."
    )
    examples = [
        "what is 15 * 7 + 9",
        "calculate sqrt of 144",
        "5 to the power of 3",
        "what is 25% of 200",
        "sin(45 degrees)",
        "circumference of a circle with radius 5",
    ]
    args_schema = {
        "expression": "The math expression to evaluate, e.g. '15 * 7 + 9' or 'sqrt(144)'"
    }

    def run(self, args: dict) -> str:
        expr = args.get("expression", "").strip()
        if not expr:
            return "Error: No expression provided"
        result = calculate(expr)
        return f"Result of '{expr}' = {result}"


if __name__ == "__main__":
    # Self-test
    tests = [
        ("2 + 2", "4"),
        ("10 * 5 - 3", "47"),
        ("sqrt(144)", "12"),
        ("2 ** 10", "1024"),
        ("100 % 3", "1"),
    ]
    print("Calculator self-test:")
    tool = CalculatorTool()
    all_ok = True
    for expr, expected in tests:
        result = calculate(expr)
        status = "✓" if result == expected else f"✗ (expected {expected})"
        print(f"  {expr} = {result}  {status}")
        if result != expected:
            all_ok = False
    print("All tests passed!" if all_ok else "Some tests FAILED!")
