"""Interactive workspace for the scalar quadratic gradient descent study."""

import csv
from fractions import Fraction
from io import StringIO
from math import isfinite
import os
import re

import streamlit as st

from numerical_lab.gradient_descent import simulate, symmetric_steps, theoretical_state
from numerical_lab.gradient_visualization import objective_figure, paired_figure, phase_figure

from lab_content import CHART_CONFIG, REPO_ROOT
from lab_state import from_labels, text

SECTION = REPO_ROOT / "chapters/02-optimization/2.1-gradient-descent"
REGIMES = {
    "monotone": ("Monotone convergence", "单调收敛"),
    "one_step": ("One-step convergence", "一步收敛"),
    "oscillatory_convergent": ("Oscillatory convergence", "振荡收敛"),
    "persistent_oscillation": ("Sustained oscillation", "持续振荡"),
    "oscillatory_divergent": ("Oscillatory divergence", "振荡发散"),
    "stationary": ("Stationary at zero step size", "零步长，状态不动"),
}
STABILITY = {
    "asymptotically_stable": ("Globally asymptotically stable", "全局渐近稳定"),
    "stable": ("Lyapunov stable", "Lyapunov 稳定"),
    "unstable": ("Unstable", "不稳定"),
}
DEFAULTS = {"gd_a": 2.0, "gd_eta": 0.25, "gd_x0": 2.0,
            "gd_iterations": 16, "gd_target": "1e-8", "gd_alpha": 0.5}


def _format(value):
    if value is None:
        return "—"
    return str(value) if isinstance(value, int) else f"{value:.10g}"


def _latex_number(value):
    number, separator, exponent = _format(value).partition("e")
    return rf"{number}\times 10^{{{int(exponent)}}}" if separator else number


def _move(step):
    st.session_state.gd_step = step


def _chart(figure, key):
    st.plotly_chart(figure, theme=None, config=CHART_CONFIG, key=key)


def _foundations(language):
    st.latex(r"x_{k+1}=(1-\eta a)x_k,\quad q=|1-\eta a|,\quad f(x_k)=q^{2k} f(x_0)")
    st.write(text(
        language,
        "For a positive curvature and a nonzero start, convergence requires 0 < ηa < 2. The zero equilibrium is Lyapunov stable on the closed boundary 0 ≤ ηa ≤ 2.",
        "当曲率为正、初值非零时，收敛要求 0 < ηa < 2。零平衡点在闭区间 0 ≤ ηa ≤ 2 上是 Lyapunov 稳定的。",
    ))
    english_proofs = language != "zh" or st.checkbox("阅读完整英文推导", key="gd_full_proofs")
    document = "mathematical-foundations.md" if english_proofs else "study-notes-zh.md"
    source = (SECTION / document).read_text(encoding="utf-8")
    for heading, body in re.findall(r"^## (.+)\n([\s\S]*?)(?=^## |\Z)", source, flags=re.MULTILINE):
        with st.expander(heading):
            st.markdown(body.strip())


def _summary(result, x0, language):
    mode = from_labels(language, REGIMES, result.regime)
    st.markdown("**" + text(language, "Dynamics for a nonzero start", "非零初值下的动力行为") + "** · " + mode)
    st.caption(text(language, "Zero equilibrium", "零平衡点") + " · " + from_labels(language, STABILITY, result.stability))
    if x0 == 0:
        st.info(text(language, "This trajectory starts at zero and stays there.", "本次从零开始，轨迹一直停在零。"))


def _explain(records, step, language):
    current = records[step]
    incoming = records[step + 1] if step + 1 < len(records) else None
    st.subheader(text(language, "Step-by-step calculation", "逐步计算"))
    labels = (
        ("State xₖ", "当前状态 xₖ", current.x),
        ("Gradient axₖ", "当前梯度 axₖ", current.gradient),
        ("Update Δx", "实际更新量 Δx", current.delta),
        ("Next state", "下一状态", incoming.x if incoming else None),
        ("Loss before", "更新前损失", current.loss),
        ("Loss after", "更新后损失", incoming.loss if incoming else None),
    )
    columns = st.columns(3)
    for index, (english, chinese, value) in enumerate(labels):
        columns[index % 3].metric(text(language, english, chinese), _format(value))
    if incoming is not None and current.delta is not None:
        st.latex(
            rf"x_{{{current.k+1}}}=x_{{{current.k}}}+\Delta x"
            rf"\simeq {_latex_number(current.x)}+({_latex_number(current.delta)})"
            rf"\simeq {_latex_number(incoming.x)}"
        )
    else:
        st.caption(text(language, "No further recorded update.", "当前记录没有下一步。"))


def _replay(result, a, x0, language, dark):
    rows = result.records
    if not rows:
        st.warning(text(language, "No finite initial state was recorded.", "没有可用的有限初始记录。"))
        return
    maximum = len(rows) - 1
    step = min(st.session_state.get("gd_step", 0), maximum)
    left, right = st.columns([3, 2])
    with left:
        _summary(result, x0, language)
        _chart(objective_figure(a, rows, step, language, dark), "gd_objective")
    with right:
        st.subheader(text(language, f"Step {step} of {maximum}", f"第 {step} 步 · 共 {maximum} 步"))
        controls = (
            ("Previous", "上一步", max(0, step-1), step == 0),
            ("Next", "下一步", min(maximum, step+1), step == maximum),
            ("Reset", "重置回放", 0, step == 0),
            ("Run all", "完整运行", maximum, step == maximum),
        )
        for column, (english, chinese, target, disabled) in zip(st.columns(4), controls, strict=True):
            column.button(
                text(language, english, chinese), key="gd_" + english.lower().replace(" ", "_"),
                disabled=disabled, on_click=_move, args=(target,), width="stretch",
            )
        _explain(rows, step, language)


def _pair(a, x0, steps, tolerance, language, dark):
    alpha = st.number_input(
        text(language, "Symmetry parameter α", "对称参数 α"),
        min_value=0.001, max_value=0.999, step=0.01, key="gd_alpha", format="%.3f",
    )
    first, second = symmetric_steps(a, alpha)
    left = simulate(a, first, x0, iterations=steps, tolerance=tolerance)
    right = simulate(a, second, x0, iterations=steps, tolerance=tolerance)
    a_box, b_box, c_box = st.columns(3)
    a_box.metric("η₁", _format(first))
    b_box.metric("η₂", _format(second))
    c_box.metric(text(language, "Theoretical q for both", "两组理论 q"), _format(alpha))
    st.latex(r"x_k^{(1)}=\alpha^k x_0,\quad x_k^{(2)}=(-\alpha)^k x_0")
    st.caption(text(
        language,
        "In exact arithmetic the errors and losses coincide. The plots show both floating-point runs.",
        "精确算术下，两组误差和损失重合。下图展示两次实际浮点递推。",
    ))
    if x0 == 0:
        st.info(text(language, "Use a nonzero start to see the two state trajectories separate.", "把初值设为非零即可看到两条状态轨迹分开。"))
    _chart(paired_figure(left.records, right.records, "x", language, dark), "gd_pair_state")
    for column, field in zip(st.columns(2), ("error", "loss"), strict=True):
        with column:
            _chart(paired_figure(left.records, right.records, field, language, dark), "gd_pair_" + field)
    matched = [(p, q) for p, q in zip(left.records, right.records)
               if p.loss is not None and q.loss is not None]
    gap = max((abs(p.loss-q.loss) for p, q in matched), default=None)
    st.metric(text(language, "Largest measured loss difference", "实测最大损失差"), _format(gap))


def _comparison(result, a, eta, x0, tolerance, language):
    first, second, third = st.columns(3)
    first.metric(text(language, "Theoretical first hit", "理论首次达标步数"), _format(result.theoretical_iterations))
    second.metric(text(language, "Recorded first hit", "实际首次达标步数"), _format(result.actual_iterations))
    third.metric(text(language, "Absolute error target", "目标绝对误差"), _format(tolerance))
    st.caption(text(
        language,
        "A dash means the exact trajectory never hits the tolerance (theory), or the recorded run did not hit it (numerical). The run keeps its full requested trajectory unless a numerical exception occurs.",
        "横线表示理论上无法达标，或实际记录的步数内未达标。除非遇到数值异常，程序会保留完整的指定迭代轨迹。",
    ))
    rows = []
    for point in result.records:
        theory = theoretical_state(a, eta, x0, point.k)
        if theory is not None and not isfinite(theory):
            theory = None
        difference = point.x - theory if theory is not None else None
        if difference is not None and not isfinite(difference):
            difference = None
        rows.append({
            "k": point.k, "x_theory": theory, "x_numeric": point.x, "difference": difference,
            "gradient": point.gradient, "delta": point.delta, "absolute_error": point.error,
            "loss": point.loss,
        })
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch", column_config={
            "x_theory": text(language, "Theoretical state", "理论状态"),
            "x_numeric": text(language, "Measured state", "实际状态"),
            "difference": text(language, "Numeric − theory", "实际值 − 理论值"),
            "gradient": text(language, "Gradient", "梯度"), "delta": "Δx",
            "absolute_error": text(language, "Absolute error", "绝对误差"),
            "loss": text(language, "Loss", "损失"),
        })
        output = StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=["a", "eta", "x0", "tolerance", *rows[0]], lineterminator="\n")
        writer.writeheader()
        writer.writerows(dict(a=a, eta=eta, x0=x0, tolerance=tolerance, **row) for row in rows)
        st.download_button(
            text(language, "Download comparison CSV", "下载对照 CSV"),
            output.getvalue(), "gradient-descent-trace.csv", mime="text/csv", on_click="ignore",
        )


def gradient_page(language, dark):
    st.header(text(language, "Gradient Descent Lab", "梯度下降实验室"))
    st.caption(text(language, "Section 2.1 · Convergence and dynamical stability for one scalar quadratic",
                    "第 2.1 节 · 一元正定二次函数的收敛性与动力系统稳定性"))
    base = os.environ.get("NUMERICAL_LAB_PORTFOLIO_URL", "http://127.0.0.1:4321/numerical-methods-lab/").rstrip("/")
    locale = "/zh" if language == "zh" else ""
    st.markdown(f"[{text(language, 'Read the companion article', '阅读配套交互文章')}]({base}{locale}/explorations/gradient-descent/)")
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    with st.container(border=True):
        c1, c2, c3, c4, c5 = st.columns(5)
        a = c1.number_input(text(language, "Curvature a", "曲率 a"), min_value=1e-6, max_value=1e6,
                            format="%.8g", key="gd_a")
        eta = c2.number_input(text(language, "Step size η", "步长 η"), min_value=0.0, max_value=1e6,
                              format="%.8g", key="gd_eta")
        x0 = c3.number_input(text(language, "Initial state x₀", "初始状态 x₀"), min_value=-1e6, max_value=1e6,
                             format="%.8g", key="gd_x0")
        steps = c4.number_input(text(language, "Iteration budget", "迭代步数"), min_value=0, max_value=200,
                                key="gd_iterations")
        target = c5.text_input(text(language, "Absolute error target", "目标绝对误差"), max_chars=32, key="gd_target")
    try:
        tolerance = float(target)
        result = simulate(a, eta, x0, iterations=steps, tolerance=tolerance)
    except (ValueError, OverflowError):
        st.error(text(language, "Use a positive finite tolerance and valid numeric parameters.", "请输入正的有限精度，以及有效的数值参数。"))
        return
    signature = (a, eta, x0, steps, tolerance)
    if st.session_state.get("gd_signature") != signature:
        st.session_state.update(gd_signature=signature, gd_step=0)
    if result.stop_reason == "nonfinite":
        st.warning(text(language, "A nonfinite operation stopped the run. Only recorded values are shown.",
                        "出现非有限计算，递推已停止。图表仅展示记录到的数值。"))
    tabs = st.tabs(tuple(text(language, *label) for label in (
        ("Iterate", "交互迭代"), ("Foundations", "数学基础"), ("Stability map", "稳定性相图"),
        ("Same Loss", "相同损失"), ("Theory vs. Run", "理论与实测"),
    )))
    with tabs[0]:
        _replay(result, a, x0, language, dark)
    with tabs[1]:
        _foundations(language)
    with tabs[2]:
        _summary(result, x0, language)
        displayed_r = _format(result.multiplier)
        st.metric("r = 1 − ηa", displayed_r)
        if displayed_r in ("-1", "0", "1") and Fraction(displayed_r) != result.exact_multiplier:
            st.caption(text(language, "The displayed r rounds to a boundary. The supplied binary64 inputs put the exact product on one side of it.",
                            "显示值舍入到了边界，但根据实际输入的浮点数计算，精确乘积仍在边界的一侧。"))
        st.caption(text(language, "The horizontal edge η = 0 is stationary.", "下边缘 η = 0 对应状态不动。"))
        _chart(phase_figure(a, eta, language, dark), "gd_phase")
    with tabs[3]:
        _pair(a, x0, steps, tolerance, language, dark)
    with tabs[4]:
        _comparison(result, a, eta, x0, tolerance, language)
