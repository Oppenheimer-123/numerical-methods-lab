"""Local Streamlit widget and result smoke tests."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
pytest.importorskip("sympy")

from streamlit.testing.v1 import AppTest

ENTRY = Path(__file__).resolve().parents[1] / "app" / "lab.py"


def _app():
    app = AppTest.from_file(str(ENTRY), default_timeout=30).run()
    assert not app.exception
    assert len(app.get("plotly_chart")) == 1
    return app


def _page(app, page):
    app.get("button_group")[0].set_value(page).run()
    assert not app.exception
    return app


@pytest.mark.parametrize(
    "case,method,reason",
    (
        ("sqrt2", "qeb", "interval_tolerance"),
        ("exp", "qeb", "interval_tolerance"),
        ("cos", "qeb", "interval_tolerance"),
        ("log", "bisection", "interval_tolerance"),
        ("multiple", "bisection", "interval_tolerance"),
        ("cusp", "bisection", "computed_zero"),
        ("pole", None, "continuity_disproved"),
    ),
)
def test_root_workspace_acceptance(case, method, reason):
    app = _page(_app(), "solve")
    app.selectbox(key="lab_example").set_value(case).run()
    app.button(key="lab_run").click().run()
    assert not app.exception
    result = app.session_state["lab_experiment"].result
    assert result.reason == reason
    if method:
        assert result.selected.algorithm == method
        assert result.selected.converged
        assert app.get("plotly_chart")
    else:
        assert result.selected is None
        assert not app.get("plotly_chart")
        assert any("not continuous" in item.value for item in app.warning)


def test_comparison_repeats_exports_and_proofs():
    app = _page(_app(), "solve")
    app.selectbox(key="lab_mode").set_value("compare").run()
    app.multiselect(key="lab_methods").set_value(["bisection", "qeb"])
    app.number_input(key="lab_repeats").set_value(3)
    app.button(key="lab_run").click().run()
    assert not app.exception
    saved = app.session_state["lab_experiment"]
    assert set(saved.timing_samples_ns) == {"bisection", "qeb"}
    assert all(len(timings) == 3 for timings in saved.timing_samples_ns.values())
    assert saved.result.envelopes
    assert len(app.get("plotly_chart")) == 2

    _page(app, "analysis")
    assert len(app.get("latex")) == 4
    assert len(app.dataframe) == 1
    _page(app, "experiments")
    assert len(app.get("download_button")) == 2
    assert len(app.get("plotly_chart")) == 2
    app.button(key="lab_make_figures").click().run()
    assert not app.exception
    assert len(app.get("download_button")) == 3
    assert app.session_state["lab_figure_zip"].startswith(b"PK")
    _page(app, "solve")
    assert app.selectbox(key="lab_mode").value == "compare"
    assert app.number_input(key="lab_repeats").value == 3


def test_certified_and_invalid_expression_in_chinese():
    app = _page(_app(), "solve")
    app.selectbox(key="lab_language").set_value("zh").run()
    app.selectbox(key="lab_mode").set_value("certified")
    app.text_input(key="lab_tolerance").set_value("1e-24")
    app.button(key="lab_run").click().run()
    assert not app.exception
    result = app.session_state["lab_experiment"].result.selected
    assert result.certified and result.converged
    assert any("严格认证" in caption.value for caption in app.caption)

    app.text_input(key="lab_expression").set_value("unknown(x)")
    app.button(key="lab_run").click().run()
    assert not app.exception
    assert any("无法启动计算" in message.value for message in app.error)
    assert not app.get("plotly_chart")
    assert "lab_experiment" not in app.session_state


def test_settings_apply_and_theory_reads_existing_document():
    app = _page(_app(), "settings")
    app.text_input[0].set_value("1e-7")
    app.number_input[0].set_value(70)
    app.multiselect[0].set_value(["svg"])
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["lab_figure_formats"] == ("svg",)
    _page(app, "solve")
    assert app.text_input(key="lab_tolerance").value == "1e-7"
    assert app.number_input(key="lab_iterations").value == 70
    _page(app, "theory")
    app.selectbox(key="lab_document").set_value("qeb").run()
    assert not app.exception
    assert any("Lipschitz" in paragraph.value for paragraph in app.markdown)
