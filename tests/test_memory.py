"""Tests for the memory/registers module."""

import pytest

from baiiplus.engine.memory import Memory


@pytest.fixture()
def mem() -> Memory:
    """A fresh memory bank."""
    return Memory()


class TestStoreRecall:
    """Basic store/recall."""

    def test_store_recall_roundtrip(self, mem: Memory) -> None:
        mem.store(3, 14.95)
        assert mem.recall(3) == 14.95

    def test_store_replaces(self, mem: Memory) -> None:
        mem.store(0, 1.0)
        mem.store(0, 2.0)
        assert mem.recall(0) == 2.0

    def test_default_zero(self, mem: Memory) -> None:
        assert mem.recall(5) == 0.0

    def test_invalid_index(self, mem: Memory) -> None:
        with pytest.raises(IndexError):
            mem.store(10, 1.0)

    def test_negative_index(self, mem: Memory) -> None:
        with pytest.raises(IndexError):
            mem.recall(-1)


class TestMemoryArithmetic:
    """Memory arithmetic operations."""

    def test_add(self, mem: Memory) -> None:
        mem.store(9, 10.0)
        mem.add(9, 5.0)
        assert mem.recall(9) == 15.0

    def test_subtract(self, mem: Memory) -> None:
        mem.store(3, 10.0)
        mem.subtract(3, 3.0)
        assert mem.recall(3) == 7.0

    def test_multiply(self, mem: Memory) -> None:
        mem.store(0, 10.0)
        mem.multiply(0, 4.0)
        assert mem.recall(0) == 40.0

    def test_divide(self, mem: Memory) -> None:
        mem.store(5, 10.0)
        mem.divide(5, 4.0)
        assert mem.recall(5) == 2.5

    def test_power(self, mem: Memory) -> None:
        mem.store(4, 3.0)
        mem.power(4, 2.0)
        assert mem.recall(4) == 9.0

    def test_divide_by_zero(self, mem: Memory) -> None:
        mem.store(5, 10.0)
        with pytest.raises(ArithmeticError):
            mem.divide(5, 0.0)

    def test_chain_ops(self, mem: Memory) -> None:
        # From the guidebook M4 example: 95 +65 -30 *95 /65 ^2
        mem.store(4, 0.0)
        mem.store(4, 95.0)
        mem.add(4, 65.0)
        mem.subtract(4, 30.0)
        mem.multiply(4, 95.0)
        mem.divide(4, 65.0)
        mem.power(4, 2.0)
        assert mem.recall(4) == pytest.approx(36100.0, rel=1e-6)


class TestClearAndAns:
    """Clearing and last-answer."""

    def test_clear_all(self, mem: Memory) -> None:
        mem.store(0, 5.0)
        mem.store(9, 9.0)
        mem.set_answer(42.0)
        mem.clear_all()
        assert mem.recall(0) == 0.0
        assert mem.recall(9) == 0.0
        assert mem.ans == 0.0

    def test_clear_register(self, mem: Memory) -> None:
        mem.store(4, 5.0)
        mem.clear_register(4)
        assert mem.recall(4) == 0.0
        assert mem.recall(0) == 0.0

    def test_set_answer(self, mem: Memory) -> None:
        mem.set_answer(123.45)
        assert mem.ans == 123.45

    def test_values_copy(self, mem: Memory) -> None:
        mem.store(1, 3.0)
        vals = mem.values()
        assert vals[1] == 3.0
        assert len(vals) == 10