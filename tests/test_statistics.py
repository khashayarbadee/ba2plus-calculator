"""Tests for the statistics worksheet."""

import pytest

from baiiplus.engine.statistics import Statistics


class TestPerfectLine:
    """Points (1,2),(2,4),(3,6) lie on y = 2x."""

    def test_regression(self) -> None:
        st = Statistics(model="LIN")
        st.add_point(1, 2)
        st.add_point(2, 4)
        st.add_point(3, 6)
        res = st.results()
        assert res["r"] == pytest.approx(1.0, abs=1e-9)
        assert res["b"] == pytest.approx(2.0, abs=1e-9)
        assert res["a"] == pytest.approx(0.0, abs=1e-9)

    def test_means(self) -> None:
        st = Statistics(model="LIN")
        st.add_point(1, 2)
        st.add_point(2, 4)
        st.add_point(3, 6)
        res = st.results()
        assert res["xbar"] == pytest.approx(2.0, abs=1e-9)
        assert res["ybar"] == pytest.approx(4.0, abs=1e-9)
        assert res["n"] == 3.0

    def test_stddev(self) -> None:
        st = Statistics(model="LIN")
        st.add_point(1, 2)
        st.add_point(2, 4)
        st.add_point(3, 6)
        res = st.results()
        # sample std dev of [1,2,3] = 1.0
        assert res["sx"] == pytest.approx(1.0, abs=1e-9)
        # population std dev = sqrt(2/3)
        assert res["sigmax"] == pytest.approx(0.81649658, abs=1e-6)


class TestNonTrivial:
    """Hand-computed values for a non-trivial set."""

    def test_hand_computed(self) -> None:
        st = Statistics(model="LIN")
        for x, y in [(1, 3), (2, 5), (4, 9), (5, 11)]:
            st.add_point(x, y)
        res = st.results()
        # y = 2x + 1 exactly
        assert res["b"] == pytest.approx(2.0, abs=1e-9)
        assert res["a"] == pytest.approx(1.0, abs=1e-9)
        assert res["r"] == pytest.approx(1.0, abs=1e-9)
        assert res["xbar"] == pytest.approx(3.0, abs=1e-9)
        assert res["ybar"] == pytest.approx(7.0, abs=1e-9)


class TestPredictions:
    def test_predict_y(self) -> None:
        st = Statistics(model="LIN")
        st.add_point(1, 2)
        st.add_point(2, 4)
        st.add_point(3, 6)
        assert st.predict_y(4) == pytest.approx(8.0, abs=1e-9)

    def test_predict_x(self) -> None:
        st = Statistics(model="LIN")
        st.add_point(1, 2)
        st.add_point(2, 4)
        st.add_point(3, 6)
        assert st.predict_x(8) == pytest.approx(4.0, abs=1e-9)


class TestOneVariable:
    def test_frequency(self) -> None:
        st = Statistics(model="1-V")
        st.add_point(1, 2)  # value 1, frequency 2
        st.add_point(2, 3)  # value 2, frequency 3
        res = st.results()
        assert res["n"] == 5.0
        assert res["xbar"] == pytest.approx(1.6, abs=1e-9)


class TestErrors:
    def test_no_data(self) -> None:
        st = Statistics(model="LIN")
        with pytest.raises(Exception):
            st.results()

    def test_ln_negative(self) -> None:
        st = Statistics(model="Ln")
        st.add_point(-1, 2)
        with pytest.raises(Exception):
            st.results()