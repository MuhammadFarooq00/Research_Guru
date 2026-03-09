from langchain_core.tools import Tool
import sys
import io
from typing import Any
from contextlib import redirect_stdout, redirect_stderr


# Safe built-in functions
SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "format": format,
    "frozenset": frozenset,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "pow": pow,
    "print": print,
    "range": range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "slice": slice,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "type": type,
    "zip": zip,
    "True": True,
    "False": False,
    "None": None,
}

# Safe modules that can be imported
SAFE_MODULES = {
    "math": __import__("math"),
    "statistics": __import__("statistics"),
    "random": __import__("random"),
    "datetime": __import__("datetime"),
    "collections": __import__("collections"),
    "itertools": __import__("itertools"),
    "functools": __import__("functools"),
    "json": __import__("json"),
    "re": __import__("re"),
}


def execute_python(code: str, timeout_seconds: int = 5) -> str:
    """
    Execute Python code in a sandboxed environment.
    Only allows safe operations - no file I/O, network, or system access.
    """
    # Check for obviously dangerous operations
    dangerous_patterns = [
        "import os",
        "import sys",
        "import subprocess",
        "import socket",
        "import urllib",
        "import requests",
        "import http",
        "__import__",
        "exec(",
        "eval(",
        "open(",
        "file(",
        "input(",
        "compile(",
        "globals(",
        "locals(",
        "vars(",
        "dir(",
        "getattr(",
        "setattr(",
        "delattr(",
        "hasattr(",
        "__",
    ]

    code_lower = code.lower()
    for pattern in dangerous_patterns:
        if pattern.lower() in code_lower:
            return f"Error: Code contains forbidden operation: {pattern}"

    # Create restricted globals
    restricted_globals = {
        "__builtins__": SAFE_BUILTINS,
        **SAFE_MODULES,
    }

    # Capture output
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            # Execute with timeout would require threading/multiprocessing
            # For simplicity, we'll just execute directly
            exec(code, restricted_globals)

        stdout_output = stdout_capture.getvalue()
        stderr_output = stderr_capture.getvalue()

        result = ""
        if stdout_output:
            result += f"Output:\n{stdout_output}"
        if stderr_output:
            result += f"\nErrors:\n{stderr_output}"
        if not result:
            result = "Code executed successfully (no output)"

        return result.strip()

    except SyntaxError as e:
        return f"Syntax Error: {e}"
    except NameError as e:
        return f"Name Error: {e} (this function/variable may not be allowed in sandbox)"
    except Exception as e:
        return f"Error: {type(e).__name__}: {e}"


def analyze_data(data_str: str) -> str:
    """
    Analyze numerical data provided as comma-separated values.
    Returns basic statistics.
    """
    try:
        import statistics

        # Parse the data
        values = [float(x.strip()) for x in data_str.split(",") if x.strip()]

        if not values:
            return "Error: No valid numbers provided"

        result = f"""Data Analysis ({len(values)} values):
- Count: {len(values)}
- Sum: {sum(values):.4f}
- Mean: {statistics.mean(values):.4f}
- Median: {statistics.median(values):.4f}
- Min: {min(values):.4f}
- Max: {max(values):.4f}
- Range: {max(values) - min(values):.4f}"""

        if len(values) > 1:
            result += f"\n- Std Dev: {statistics.stdev(values):.4f}"
            result += f"\n- Variance: {statistics.variance(values):.4f}"

        return result

    except ValueError as e:
        return f"Error parsing data: {e}"
    except Exception as e:
        return f"Error: {e}"


code_executor_tool = Tool(
    name="python_executor",
    description="""Execute Python code in a safe sandbox. Use this for:
- Mathematical calculations
- Data analysis
- String manipulation
- List/dict operations

Available modules: math, statistics, random, datetime, collections, itertools, functools, json, re

Restrictions: No file I/O, no network access, no system operations.
Input should be valid Python code as a string.""",
    func=execute_python,
)

data_analysis_tool = Tool(
    name="analyze_data",
    description="Analyze numerical data. Input should be comma-separated numbers (e.g., '1,2,3,4,5'). Returns count, sum, mean, median, min, max, range, std dev, and variance.",
    func=analyze_data,
)
