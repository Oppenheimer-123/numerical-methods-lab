"""Streamlit acceptance tests for the scalar gradient descent workspace."""

import json
import math
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
pytest.importorskip("sympy")

from streamlit.testing.v1 import AppTest

ENTRY = Path(__file__).resolve().parents[1] / "app" / "lab.py"


def _open_gradient():
    app = AppTest.from_file(str(ENTRY), default_timeout=30).run()
    app.button(key="overview_gradient").click().run()
    assert not app.exception
    return app


def _metric(app, label):
    return next(item.value for item in app.metric if item.label == label)


def _figure(app, key):
    return json.loads(next(item.proto.spec for item in app.get("plotly_chart") if item.key == key))


def test_replay_shows_the_recorded_steps_and_buttons():
    app = _open_gradient()
    assert _metric(app, "State xₖ") == "2"
    assert _metric(app, "Gradient axₖ") == "4"
    assert _metric(app, "Update Δx") == "-1"
    assert _metric(app, "Next state") == "1"
    assert _metric(app, "Loss after") == "1"

    app.button(key="gd_next").click().run()
    assert _metric(app, "State xₖ") == "1"
    app.button(key="gd_previous").click().run()
    assert _metric(app, "State xₖ") == "2"
    app.button(key="gd_run_all").click().run()
    assert any("Step 16 of 16" == heading.value for heading in app.subheader)
    assert _metric(app, "Next state") == "—"
    app.button(key="gd_reset").click().run()
    assert app.session_state["gd_step"] == 0
    assert not app.exception


def test_phase_marker_and_pair_use_consistent_parameters():
    app = _open_gradient()
    app.number_input(key="gd_eta").set_value(0.75).run()
    assert "Oscillatory convergence" in " ".join(item.value for item in app.markdown)
    assert _metric(app, "r = 1 − ηa") == "-0.5"
    assert _figure(app, "gd_phase")["data"][-1]["y"] == [0.75]

    states = _figure(app, "gd_pair_state")["data"]
    losses = _figure(app, "gd_pair_loss")["data"]
    assert states[0]["y"][1] == 1.0
    assert states[1]["y"][1] == -1.0
    assert losses[0]["y"] == losses[1]["y"]
    assert _metric(app, "Largest measured loss difference") == "0"
    app.number_input(key="gd_eta").set_value(math.nextafter(1, 0)).run()
    assert _metric(app, "r = 1 − ηa") == "-1"
    assert any("rounds to a boundary" in caption.value for caption in app.caption)
    assert "Oscillatory convergence" in " ".join(item.value for item in app.markdown)


def test_comparison_table_download_and_language_switch():
    app = _open_gradient()
    table = app.dataframe[0].value
    assert table.loc[1, "x_numeric"] == table.loc[1, "x_theory"] == 1
    assert table.loc[1, "gradient"] == 2
    assert any(item.proto.label == "Download comparison CSV" for item in app.get("download_button"))

    app.selectbox(key="lab_language").set_value("zh").run()
    assert not app.exception
    assert any(item.value == "梯度下降实验室" for item in app.header)
    assert _metric(app, "当前状态 xₖ") == "2"
    assert any(item.label == "阅读完整英文推导" for item in app.checkbox)


def test_invalid_target_does_not_crash_or_show_stale_figures():
    app = _open_gradient()
    app.text_input(key="gd_target").set_value("NaN").run()
    assert not app.exception
    assert app.error
    assert not app.get("plotly_chart")


def test_gradient_lab_deep_link_preserves_normal_navigation():
    app = AppTest.from_file(str(ENTRY), default_timeout=30)
    app.query_params["lab"] = "gradient"
    app.run()
    assert not app.exception
    assert any(item.value == "Gradient Descent Lab" for item in app.header)
    assert any("/numerical-methods-lab/explorations/gradient-descent/" in item.value for item in app.markdown)

    app.get("button_group")[0].set_value("solve").run()
    assert not app.exception
    assert any(item.value == "Root Finding" for item in app.header)
