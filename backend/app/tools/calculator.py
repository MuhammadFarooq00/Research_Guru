from langchain_core.tools import Tool
import math
import re
from typing import Union


def safe_eval(expression: str) -> Union[float, str]:
    """
    Safely evaluate mathematical expressions.
    Only allows basic math operations and common functions.
    """
    # Define allowed names (functions and constants)
    allowed_names = {
        # Basic math functions
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        # Math module functions
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
        "log10": math.log10,
        "log2": math.log2,
        "exp": math.exp,
        "floor": math.floor,
        "ceil": math.ceil,
        "factorial": math.factorial,
        # Constants
        "pi": math.pi,
        "e": math.e,
    }

    # Clean the expression
    expression = expression.strip()

    # Remove any potentially dangerous characters
    if any(char in expression for char in ["__", "import", "exec", "eval", "open", "file"]):
        return "Error: Invalid expression - contains forbidden characters"

    try:
        # Use eval with restricted globals and locals
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return float(result)
    except ZeroDivisionError:
        return "Error: Division by zero"
    except ValueError as e:
        return f"Error: Invalid value - {str(e)}"
    except Exception as e:
        return f"Error: Could not evaluate expression - {str(e)}"


def calculate(expression: str) -> str:
    """
    Perform mathematical calculations.
    Supports basic arithmetic, trigonometry, logarithms, and common math functions.
    """
    result = safe_eval(expression)

    if isinstance(result, str):
        return result

    # Format the result nicely
    if result == int(result):
        return f"Result: {int(result)}"
    else:
        # Round to reasonable precision
        return f"Result: {round(result, 10)}"


def calculate_percentage(value: float, percentage: float) -> str:
    """Calculate a percentage of a value."""
    result = value * (percentage / 100)
    return f"{percentage}% of {value} = {result}"


def calculate_percentage_change(old_value: float, new_value: float) -> str:
    """Calculate percentage change between two values."""
    if old_value == 0:
        return "Error: Cannot calculate percentage change from zero"
    change = ((new_value - old_value) / old_value) * 100
    direction = "increase" if change > 0 else "decrease" if change < 0 else "no change"
    return f"Percentage change: {abs(change):.2f}% {direction}"


calculator_tool = Tool(
    name="calculator",
    description="""Perform mathematical calculations. Supports:
- Basic arithmetic: +, -, *, /, ** (power), % (modulo)
- Functions: sqrt, sin, cos, tan, log, log10, exp, abs, round, floor, ceil, factorial
- Constants: pi, e
- Examples: "2 + 2", "sqrt(16)", "sin(pi/2)", "log(100)", "factorial(5)"
Input should be a mathematical expression as a string.""",
    func=calculate,
)


# Additional math tools for convenience
percentage_tool = Tool(
    name="percentage",
    description="Calculate a percentage of a value. Input format: 'value,percentage' (e.g., '200,15' calculates 15% of 200)",
    func=lambda x: calculate_percentage(*map(float, x.split(","))),
)

percentage_change_tool = Tool(
    name="percentage_change",
    description="Calculate percentage change between two values. Input format: 'old_value,new_value' (e.g., '100,150' shows 50% increase)",
    func=lambda x: calculate_percentage_change(*map(float, x.split(","))),
)
