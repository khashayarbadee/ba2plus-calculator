"""Memory registers and last-answer tracking for the BA II Plus.

The real calculator provides 10 memories (M0-M9) accessible via STO/RCL plus a
digit key, memory arithmetic, and a Last Answer (ANS) feature. This module
implements all of them.
"""

from __future__ import annotations

from typing import Optional


class Memory:
    """The calculator's 10 storage registers and last-answer register.

    Attributes:
        regs: List of 10 register values.
        ans: The last computed/entered answer.
    """

    def __init__(self) -> None:
        """Initialize all registers to zero and ANS to zero."""
        self.regs: list[float] = [0.0] * 10
        self.ans: float = 0.0

    # --- basic storage -----------------------------------------------------

    def store(self, index: int, value: float) -> None:
        """Store ``value`` into register ``index`` (0-9)."""
        self._check_index(index)
        self.regs[index] = value

    def recall(self, index: int) -> float:
        """Return the value stored in register ``index`` (0-9)."""
        self._check_index(index)
        return self.regs[index]

    def set_answer(self, value: float) -> None:
        """Record the last answer (called whenever a computation completes)."""
        self.ans = value

    # --- Memory arithmetic -------------------------------------------------

    def add(self, index: int, value: float) -> None:
        """Add ``value`` to the register at ``index``."""
        self._check_index(index)
        self.regs[index] += value

    def subtract(self, index: int, value: float) -> None:
        """Subtract ``value`` from the register at ``index``."""
        self._check_index(index)
        self.regs[index] -= value

    def multiply(self, index: int, value: float) -> None:
        """Multiply the register at ``index`` by ``value``."""
        self._check_index(index)
        self.regs[index] *= value

    def divide(self, index: int, value: float) -> None:
        """Divide the register at ``index`` by ``value``."""
        self._check_index(index)
        if value == 0:
            raise ArithmeticError("Error 1: Division by zero")
        self.regs[index] /= value

    def power(self, index: int, value: float) -> None:
        """Raise the register at ``index`` to the power ``value``."""
        self._check_index(index)
        self.regs[index] **= value

    # --- Clearing ----------------------------------------------------------

    def clear_all(self) -> None:
        """Zero all registers and ANS."""
        self.regs = [0.0] * 10
        self.ans = 0.0

    def clear_register(self, index: int) -> None:
        """Zero a single register."""
        self.store(index, 0.0)

    # --- Iteration / helpers ----------------------------------------------

    def values(self) -> list[float]:
        """Return a copy of all register values."""
        return list(self.regs)

    @staticmethod
    def _check_index(index: int) -> None:
        """Validate a register index (0-9)."""
        if not (0 <= index <= 9):
            raise IndexError(f"Memory index out of range: {index}")