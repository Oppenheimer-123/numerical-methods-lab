"""Regression tests for plotting with solver data and proved-domain gates."""

from fractions import Fraction
from types import SimpleNamespace
from xml.etree import ElementTree

import pytest


def test_rejected_result_does_not_evaluate_or_draw(tmp_path):
    from root_finding.intelligent.plotting import plot_result

    def prohibited(_):
        pytest.fail("plotting evaluated an interval without proved continuity")

    result = SimpleNamespace(
        analysis=SimpleNamespace(continuity=SimpleNamespace(status="disproved")),
        function=prohibited,
        runs=(object(),),
    )
    output = tmp_path / "figures"
    assert plot_result(result, output) == []
    assert not output.exists()


def test_plot_exports_stay_inside_the_proved_interval(tmp_path):
    pytest.importorskip("matplotlib")
    from root_finding.intelligent.plotting import plot_result

    from PIL import Image

    lower, upper = Fraction(1, 10), Fraction(11, 10)
    samples = []

    def actual_function(x):
        assert lower <= Fraction(x) <= upper
        samples.append(x)
        return x - 0.5

    def run(algorithm):
        return SimpleNamespace(
            algorithm=algorithm, root=0.5, converged=True,
            elapsed_ns=5_000, n_f=3, n_df=1, n_lipschitz=None,
            history=(
                SimpleNamespace(iteration=0, interval=(lower, upper), residual=0.6),
                SimpleNamespace(iteration=1, interval=(0.5, 0.5), residual=0.0),
            ),
        )

    result = SimpleNamespace(
        analysis=SimpleNamespace(
            interval=(lower, upper), continuity=SimpleNamespace(status="proved")
        ),
        variable="s", function=actual_function, envelopes=(),
        runs=(run("bisection"), run("newton")),
    )
    paths = plot_result(result, tmp_path)
    assert samples and {path.suffix for path in paths} == {".pdf", ".svg", ".png"}
    assert len(paths) == 6
    for path in paths:
        assert path.stat().st_size > 0
        if path.suffix == ".svg":
            root = ElementTree.parse(path).getroot()
            assert root.findall(".//{http://www.w3.org/2000/svg}text")
        if path.suffix == ".png":
            with Image.open(path) as image:
                assert abs(image.info["dpi"][0] - 600) < 0.05
