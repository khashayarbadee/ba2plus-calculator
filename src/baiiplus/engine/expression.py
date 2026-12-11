"""Expression parser and evaluator for the BA II Plus.

Implements both calculation methods of the real calculator:
- AOS (Algebraic Operating System): standard operator precedence
  (highest to lowest): %  x!  y^x  x /  + -
- Chn (chain): strict left-to-right evaluation.

The `%` operator follows the hardware behavior:
- ``A + B%``   -> ``A + A*B/100``  (percent add-on)
- ``A - B%``   -> ``A - A*B/100``  (percent discount)
- ``A x B%``   -> ``A*B/100``      (percent of; final result)
- ``A / B%``   -> ``A/(B/100)``    (inverse percent)

Parentheses control grouping. Unary minus is supported.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Union

from baiiplus.engine.formatting import CalcError

Token = Union[str, float]


class ParseError(CalcError):
    """Raised for malformed expressions (maps to Error 5/6)."""


# AOS operator precedence (higher binds tighter).
_PRECEDENCE: dict[str, int] = {
    "+": 10,
    "-": 10,
    "*": 20,
    "/": 20,
    "^": 30,
    "u": 40,  # unary minus
    "%": 50,
    "!": 60,
}


@dataclass
class Expression:
    """A parsed expression.

    Attributes:
        text: The source text.
        chain: Whether chain mode is active.
        tokens: Token list produced by :func:`tokenize`.
    """

    text: str
    chain: bool = False
    tokens: list[Token] = field(default_factory=list)


def tokenize(text: str) -> list[Token]:
    """Split an input string into tokens.

    Handles digits, decimal point, ``+ - * / ( ) % ! ^``.

    Args:
        text: The expression text.

    Returns:
        List of tokens.

    Raises:
        ParseError: On unknown characters.
    """
    tokens: list[Token] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch.isdigit() or ch == ".":
            j = i
            while j < n and (text[j].isdigit() or text[j] == "."):
                j += 1
            num_text = text[i:j]
            if num_text.count(".") > 1:
                raise ParseError("Error 5: Invalid number")
            tokens.append(num_text)
            i = j
            continue
        if ch in "+-*/()%!":
            tokens.append(ch)
            i += 1
            continue
        if ch == "^":
            tokens.append("^")
            i += 1
            continue
        raise ParseError(f"Error 6: Unexpected character {ch!r}")
    return tokens


def _is_number(tok: Token) -> bool:
    """Return True if tok parses as a numeric literal."""
    return isinstance(tok, str) and tok.replace(".", "", 1).isdigit()


def to_rpn(tokens: list[Token]) -> list[Token]:
    """Convert an infix token list to Reverse Polish Notation (shunting-yard).

    Args:
        tokens: Infix tokens from :func:`tokenize`.

    Returns:
        RPN token list.

    Raises:
        ParseError: On unbalanced parentheses or misplaced operators.
    """
    output: list[Token] = []
    stack: list[Token] = []
    prev: Token | None = None

    for tok in tokens:
        if _is_number(tok):
            output.append(float(tok))
        elif tok in ("+", "-"):
            is_unary = prev is None or prev in ("(", "*", "/", "+", "-", "^", "%")
            if is_unary and tok == "-":
                stack.append("u")
            elif is_unary and tok == "+":
                pass  # unary plus is a no-op
            else:
                _pop_operator(stack, output, _PRECEDENCE[tok])
                stack.append(tok)
        elif tok in ("*", "/", "^", "%"):
            _pop_operator(stack, output, _PRECEDENCE[tok])
            stack.append(tok)
        elif tok == "!":
            if prev is None:
                raise ParseError("Error 5: x! needs an argument")
            output.append("!")
        elif tok == "(":
            stack.append("(")
        elif tok == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if not stack:
                raise ParseError("Error 6: Unbalanced parentheses")
            stack.pop()
        else:
            raise ParseError(f"Error 6: Unknown token {tok!r}")
        prev = tok

    while stack:
        tok = stack.pop()
        if tok == "(":
            raise ParseError("Error 6: Unbalanced parentheses")
        output.append(tok)

    return output


def _pop_operator(stack: list[Token], output: list[Token], precedence: int) -> None:
    """Pop operators from the stack with higher or equal precedence."""
    while stack and stack[-1] != "(":
        top = stack[-1]
        if top in ("u",):
            output.append(stack.pop())
            continue
        if _PRECEDENCE.get(str(top), 0) >= precedence:
            output.append(stack.pop())
        else:
            break


def evaluate_rpn(rpn: list[Token]) -> float:
    """Evaluate an RPN token list with BA II Plus ``%`` semantics.

    Args:
        rpn: RPN tokens from :func:`to_rpn`.

    Returns:
        The numeric result.

    Raises:
        CalcError: On domain errors, division by zero, etc.
    """
    stack: list[float] = []
    for tok in rpn:
        if isinstance(tok, float):
            stack.append(tok)
            continue
        if tok == "%":
            # Percent: A * B% where A is the next value down (peeked).
            b = stack.pop()
            if stack:
                a = stack[-1]
                stack.append(a * b / 100.0)
            else:
                stack.append(b / 100.0)
            continue
        if tok == "!":
            v = stack.pop()
            if v < 0 or v != int(v) or v > 69:
                raise CalcError("Error 2: Factorial domain")
            stack.append(float(math.factorial(int(v))))
            continue
        if tok == "u":
            v = stack.pop()
            stack.append(-v)
            continue
        # Binary operators
        b = stack.pop()
        a = stack.pop()
        if tok == "+":
            stack.append(a + b)
        elif tok == "-":
            stack.append(a - b)
        elif tok == "*":
            stack.append(a * b)
        elif tok == "/":
            if b == 0:
                raise CalcError("Error 1: Division by zero")
            stack.append(a / b)
        elif tok == "^":
            try:
                stack.append(a**b)
            except (ValueError, OverflowError, ZeroDivisionError):
                raise CalcError("Error 2: Invalid power")
        else:
            raise ParseError(f"Error 6: Unknown RPN token {tok!r}")

    if not stack:
        raise ParseError("Error 6: Empty expression")
    return stack[-1]


def evaluate(text: str, chain: bool = False) -> float:
    """Evaluate an expression string.

    Args:
        text: The expression (e.g. ``"(2+3)*4"``).
        chain: If True, chain (left-to-right) mode; otherwise AOS.

    Returns:
        The result.

    Raises:
        ParseError / CalcError: On invalid expressions.
    """
    if chain:
        return _evaluate_chain(text)
    tokens = tokenize(text)
    rpn = to_rpn(tokens)
    return evaluate_rpn(rpn)


def _evaluate_chain(text: str) -> float:
    """Chain mode: strict left-to-right evaluation.

    Args:
        text: Expression text.

    Returns:
        The result.
    """
    tokens = tokenize(text)

    def parse_expr(idx: int) -> tuple[float, int]:
        value, idx = parse_term(idx)
        while idx < len(tokens):
            tok = tokens[idx]
            if tok in ("*", "/"):
                rhs, idx = parse_term(idx + 1)
                if tok == "*":
                    value = value * rhs
                else:
                    if rhs == 0:
                        raise CalcError("Error 1: Division by zero")
                    value = value / rhs
            elif tok in ("+", "-"):
                rhs, idx = parse_term(idx + 1)
                value = value + rhs if tok == "+" else value - rhs
            elif tok == "%":
                value = value / 100.0
                idx += 1
            else:
                break
        return value, idx

    def parse_term(idx: int) -> tuple[float, int]:
        if idx >= len(tokens):
            raise ParseError("Error 6: Unexpected end of expression")
        tok = tokens[idx]
        if tok == "(":
            value, idx = parse_expr(idx + 1)
            if idx < len(tokens) and tokens[idx] == ")":
                idx += 1
            return value, idx
        if _is_number(tok):
            return float(tok), idx + 1
        if tok == "-":
            value, idx = parse_term(idx + 1)
            return -value, idx
        if tok == "+":
            return parse_term(idx + 1)
        if tok in ("*", "/", "^", "%"):
            return 0.0, idx + 1
        raise ParseError(f"Error 6: Unexpected token {tok!r}")

    result, _ = parse_expr(0)
    return result