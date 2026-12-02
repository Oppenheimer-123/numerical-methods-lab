"""Root-finding workspace, proofs and numerical experiment views."""

from fractions import Fraction
from math import isfinite
from statistics import median
from time import perf_counter_ns

import streamlit as st
import sympy as sp

from numerical_lab.reporting import export_csv, export_figures, export_json, verification_status
from numerical_lab.root_finding import COMPARISON_METHODS, ROOT_METHODS, RootProblem, run_root_experiment
from numerical_lab.visualization import convergence_figure, cost_figure, envelope_figure, function_figure

from lab_content import CHART_CONFIG
from lab_state import EXAMPLES, METHODS, REASONS, STATUSES, from_labels, load_example, navigate, text

PROOFS = (
    ("domain", "Domain", "定义域"),
    ("continuity", "Continuity", "连续性"),
    ("differentiability", "Differentiability", "可导性"),
    ("opposite_signs", "Opposite endpoint signs", "端点异号"),
    ("monotonicity", "Monotonicity", "单调性"),
    ("existence", "Root exists", "根的存在性"),
    ("unique_root", "Unique root", "根的唯一性"),
)
METRICS = {
    "width": ("Bracket width", "区间宽度"),
    "residual": ("Absolute residual", "绝对残差"),
    "reference_error": ("Error against exact root", "与已验证真根的误差"),
    "width_order": ("Empirical width order", "区间宽度经验收敛阶"),
}
VERIFICATION = {
    "certified": ("Strictly certified", "严格认证"),
    "checked_float": ("Checked float result", "已复核的浮点结果"),
    "floating_point": ("Float result", "浮点结果"),
    "unverified": ("Unverified", "未通过复核"),
}


def _number(value):
    if value is None:
        return "—"
    if isinstance(value, int):
        return str(value)
    try:
        number = float(value)
    except OverflowError:
        return str(value)
    if not isfinite(number) or (number == 0 and value != 0):
        return str(value)
    return f"{number:.12g}"


def _interval(interval):
    if interval is None:
        return "—"
    return f"[{_number(interval[0])}, {_number(interval[1])}]"


def _residual(run):
    return run.history[-1].residual if run.history and run.history[-1].estimate == run.root else None


def _result():
    return st.session_state.get("lab_experiment")


def _empty(language):
    st.info(text(language, "Run an expression from Root Finding to see its results here.", "请先在求根页运行一个表达式。"))
    st.button(text(language, "Open Root Finding", "打开求根"), on_click=navigate, args=("solve",))


def _chart(figure, key):
    if figure is not None:
        st.plotly_chart(figure, theme=None, config=CHART_CONFIG, key=key)


def _method(language, key):
    return from_labels(language, METHODS, key)


def _reason(language, key):
    return from_labels(language, REASONS, key)


def _load_selected_example():
    load_example(st.session_state.lab_example)


def _inputs(language):
    st.subheader(text(language, "Problem", "问题"))
    st.selectbox(
        text(language, "Example", "验收算例"), tuple(EXAMPLES), key="lab_example",
        format_func=lambda case: text(language, *EXAMPLES[case][3:]),
        on_change=_load_selected_example,
    )
    expression = st.text_input(
        text(language, "Function expression", "函数表达式"), max_chars=512,
        key="lab_expression", help=text(
            language, "ASCII syntax: x**2, sin(x), cos(x), exp(x), log(x), abs(x).",
            "使用 ASCII 语法，例如 x**2、sin(x)、cos(x)、exp(x)、log(x)、abs(x)。",
        ),
    )
    lower_column, upper_column = st.columns(2)
    lower = lower_column.text_input(text(language, "Lower endpoint", "左端点"), key="lab_lower", max_chars=80)
    upper = upper_column.text_input(text(language, "Upper endpoint", "右端点"), key="lab_upper", max_chars=80)
    mode = st.selectbox(
        text(language, "Mode / method", "模式／算法"), tuple(ROOT_METHODS), key="lab_mode",
        format_func=lambda method: _method(language, method),
    )
    methods = ()
    if mode == "compare":
        methods = tuple(st.multiselect(
            text(language, "Algorithms to compare", "对照算法"), COMPARISON_METHODS,
            key="lab_methods", format_func=lambda method: _method(language, method),
        ))
    initial = None
    if mode == "newton" or "newton" in methods:
        initial = st.text_input(
            text(language, "Newton initial point (optional)", "牛顿法初始点（可选）"),
            key="lab_initial", max_chars=80, placeholder=text(language, "Interval midpoint", "区间中点"),
        ).strip() or None
    with st.expander(text(language, "Precision and repetition", "精度与重复测量")):
        tolerance = st.text_input(
            text(language, "Absolute tolerance", "目标绝对精度"), key="lab_tolerance", max_chars=80,
        )
        iterations = st.number_input(
            text(language, "Maximum iterations", "最大迭代次数"),
            min_value=1, max_value=1000, key="lab_iterations",
        )
        repeats = st.number_input(
            text(language, "Repeated measurements", "重复运行次数"), min_value=1, max_value=10,
            key="lab_repeats", help=text(
                language, "The first run supplies plots. All repeats contribute measured times.",
                "图表使用第一次运行轨迹，耗时统计使用全部重复运行。",
            ),
        )
        reference = st.text_input(
            text(language, "Exact reference root (optional)", "精确参考根（可选）"),
            key="lab_reference", max_chars=80, help=text(
                language, "Error curves use the reference only if exact zero is proved on the analyzed interval.",
                "仅在分析区间内能证明该点恰为零时绘制误差曲线。",
            ),
        ).strip() or None
    problem = RootProblem(
        expression, lower, upper, tolerance, int(iterations), initial, reference,
    )
    requested = (problem, mode, methods, int(repeats))
    if st.button(text(language, "Run calculation", "运行求解"), key="lab_run", type="primary", width="stretch"):
        st.session_state.pop("lab_experiment", None)
        st.session_state.pop("lab_figure_zip", None)
        try:
            if mode == "compare" and len(methods) < 2:
                raise ValueError(text(language, "Select at least two comparison methods.", "请至少选择两种对照算法。"))
            with st.spinner(text(language, "Analyzing and solving…", "正在分析与求解…")):
                st.session_state.lab_experiment = run_root_experiment(
                    problem, mode=mode, methods=methods, repeats=int(repeats),
                )
            st.session_state.lab_submitted = requested
        except (ValueError, ArithmeticError) as error:
            st.error(text(language, "The calculation could not start.", "无法启动计算。"))
            st.text(str(error))
    return requested


def _result_header(result, language):
    if result.selected is None:
        st.warning(_reason(language, result.reason))
        st.caption(result.decision)
        return
    run = result.selected
    if run.converged:
        st.badge(_reason(language, run.reason), icon=":material/check:", color="green")
    else:
        st.warning(_reason(language, run.reason))
    root_name = text(language, "Root estimate", "根的估计值") if run.converged else text(language, "Last estimate", "最后的估计值")
    a, b, c = st.columns(3)
    a.metric(root_name, _number(run.root))
    b.metric(text(language, "Method", "算法"), _method(language, run.algorithm))
    c.metric(text(language, "Iterations", "迭代次数"), _number(run.iterations))
    if run.interval is not None:
        label = text(language, "Returned interval", "返回区间")
        if not run.converged and run.error_bound is None:
            label = text(language, "Unverified candidate interval", "未验证的候选区间")
        st.caption(f"{label} `{_interval(run.interval)}`")
    status = from_labels(language, VERIFICATION, verification_status(run))
    bound = text(language, "Position error bound", "位置误差上界")
    st.caption(f"{status} · {bound} `{_number(run.error_bound)}`")
    if run.certified and isinstance(run.root, Fraction):
        with st.expander(text(language, "Exact rational result", "精确有理数结果")):
            st.code(str(run.root), language=None)
            if run.interval is not None:
                st.code(f"[{run.interval[0]}, {run.interval[1]}]", language=None)
            st.code(f"error_bound = {run.error_bound}", language=None)
    if run.detail:
        st.caption(run.detail)


def root_page(language, dark):
    st.header(text(language, "Root Finding", "求根"))
    st.caption(text(
        language, "Enter a formula and bracket. Inspect the method, result and actual iteration trace.",
        "输入函数与区间，查看所选算法、计算结果和实际迭代轨迹。",
    ))
    left, right = st.columns([4, 8], gap="large")
    with left, st.container(border=True, key="lab_root_inputs"):
        requested = _inputs(language)
    with right, st.container(border=True, key="lab_primary_chart"):
        experiment = _result()
        if experiment is None:
            st.subheader(text(language, "Function & trajectory", "函数与迭代轨迹"))
            st.info(text(language, "Run a calculation to see its plot and result.", "运行求解后查看函数图与结果。"))
            return
        result = experiment.result
        st.subheader(text(language, "Calculation result", "计算结果"))
        st.code(result.source, language=None)
        if requested != st.session_state.get("lab_submitted"):
            st.info(text(language, "Showing the last submitted inputs.", "当前展示上一次提交的输入。"))
        _result_header(result, language)
        tabs = st.tabs((text(language, "Function", "函数图像"), text(language, "QEB replay", "QEB 回放")))
        with tabs[0]:
            figure = function_figure(result, language=language, dark=dark)
            if figure is None:
                st.info(text(language, "No continuous, finite function curve was established for this interval.", "该区间无法绘制已确认连续的有限函数曲线。"))
            _chart(figure, "lab_function")
        with tabs[1]:
            if result.envelopes:
                index = 0
                if len(result.envelopes) > 1:
                    index = st.select_slider(
                        text(language, "Iteration with an accepted envelope", "已接受包围的迭代轮次"),
                        range(len(result.envelopes)), format_func=lambda i: str(result.envelopes[i].iteration),
                        key=f"lab_envelope_{id(experiment)}",
                    )
                if len(result.envelopes) == 1:
                    st.caption(text(language, f"Accepted at iteration {result.envelopes[0].iteration}.", f"第 {result.envelopes[0].iteration} 轮接受二次包围。"))
                _chart(envelope_figure(result, index, language=language, dark=dark), "lab_envelope")
            else:
                st.info(text(language, "This run did not accept a QEB enclosure step.", "这次计算没有接受 QEB 二次包围步骤。"))
        analysis_button, experiments_button = st.columns(2)
        analysis_button.button(
            text(language, "View mathematical analysis", "查看数学分析"), on_click=navigate, args=("analysis",),
            width="stretch",
        )
        experiments_button.button(
            text(language, "View experiment results", "查看数值实验"), on_click=navigate, args=("experiments",),
            width="stretch",
        )


def analysis_page(language, _dark):
    st.header(text(language, "Mathematical analysis", "数学分析"))
    experiment = _result()
    if experiment is None:
        _empty(language)
        return
    result = experiment.result
    analysis = result.analysis
    expressions, proofs = st.columns([4, 7], gap="large")
    with expressions, st.container(border=True):
        st.subheader(text(language, "Function and derivatives", "函数及导数"))
        variable = sp.latex(result.variable)
        st.latex(f"f({variable}) = {sp.latex(result.expression)}")
        st.latex(f"f'({variable}) = {sp.latex(result.first_derivative)}")
        if result.second_derivative is not None:
            st.latex(f"f''({variable}) = {sp.latex(result.second_derivative)}")
        else:
            st.caption(text(language, "A classical second derivative is unavailable here.", "此处无法给出经典二阶导数。"))
        st.markdown("**" + text(language, "Original domain constraints", "原始定义域约束") + "**")
        for condition in analysis.domain_conditions:
            st.code(condition, language=None)
        st.caption(text(language, "Analyzed interval", "分析区间") + f" `{_interval(analysis.interval)}`")
        for endpoint in analysis.endpoints:
            st.caption(f"x = `{endpoint.x}` · f(x) ≈ `{_number(endpoint.approximate)}` · sign `{_number(endpoint.sign)}`")
    with proofs, st.container(border=True):
        st.subheader(text(language, "Mathematical conditions", "数学条件"))
        headers = tuple(text(language, *label) for label in (
            ("Condition", "条件"), ("Status", "状态"), ("Evidence", "依据"),
        ))
        rows = []
        for name, english, chinese in PROOFS:
            proof = experiment.existence if name == "existence" else getattr(analysis, name)
            rows.append(dict(zip(headers, (text(language, english, chinese), from_labels(language, STATUSES, proof.status), proof.basis))))
        st.dataframe(rows, hide_index=True, width="stretch")
        bound = analysis.lipschitz
        st.markdown("**" + text(language, "Lipschitz upper bound", "Lipschitz 上界") + "**")
        st.caption(from_labels(language, STATUSES, bound.status) + " · " + bound.basis)
        if bound.exact_upper is not None:
            st.latex(rf"\operatorname{{Lip}}(f') \leq {sp.latex(sp.Rational(bound.exact_upper.numerator, bound.exact_upper.denominator))}")
            st.caption(text(language, "Rounded numeric upper bound", "向上舍入的数值上界") + f" `{_number(bound.value)}`")
        st.markdown("**" + text(language, "Method selection", "选法理由") + "**")
        st.write(result.decision)


def _summary(experiment, language):
    def label(english, chinese):
        return text(language, english, chinese)
    rows = []
    for run in experiment.result.runs:
        timings = experiment.timing_samples_ns.get(run.algorithm, ())
        width = run.interval[1] - run.interval[0] if run.interval is not None else None
        rows.append({
            label("Method", "算法"): _method(language, run.algorithm),
            label("Converged", "收敛"): run.converged,
            label("Iterations", "迭代"): run.iterations,
            label("f calls", "函数调用"): run.n_f,
            label("f′ calls", "导数调用"): run.n_df,
            label("L requests", "上界查询"): run.n_lipschitz,
            label("Median solve (ms)", "求解中位耗时（毫秒）"): round(median(timings) / 1e6, 6) if timings else None,
            label("Estimate", "估计值"): _number(run.root),
            label("Residual", "残差"): _number(_residual(run)),
            label("Width", "区间宽度"): _number(width),
            label("Verification", "认证与复核"): from_labels(language, VERIFICATION, verification_status(run)),
            label("Stop reason", "停止原因"): _reason(language, run.reason),
        })
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.warning(_reason(language, experiment.result.reason))
    for message in experiment.result.skipped:
        st.caption(message)


def _exports(experiment, language):
    st.subheader(text(language, "Export experiment", "导出实验"))
    a, b, c = st.columns(3)
    a.download_button(
        text(language, "Download JSON", "下载 JSON"), export_json(experiment),
        "root-finding.json", "application/json", on_click="ignore", width="stretch",
    )
    b.download_button(
        text(language, "Download CSV", "下载 CSV"), export_csv(experiment),
        "root-finding.csv", "text/csv", on_click="ignore", width="stretch",
    )
    formats = st.session_state.get("lab_figure_formats", ("pdf", "svg", "png"))
    if formats and experiment.result.runs:
        with c:
            if st.button(text(language, "Prepare figures", "生成图表文件"), key="lab_make_figures", width="stretch"):
                st.session_state.lab_figure_zip = export_figures(experiment, formats=formats)
                if st.session_state.lab_figure_zip is None:
                    st.info(text(language, "No exportable plots for this result.", "此结果没有可导出的图表。"))
            if st.session_state.get("lab_figure_zip"):
                st.download_button(
                    text(language, "Download figures ZIP", "下载图表 ZIP"),
                    st.session_state.lab_figure_zip, "root-finding-figures.zip",
                    "application/zip", on_click="ignore", width="stretch",
                )


def experiments_page(language, dark):
    st.header(text(language, "Numerical experiments", "数值实验"))
    experiment = _result()
    if experiment is None:
        _empty(language)
        return
    result = experiment.result
    st.code(result.source, language=None)
    _summary(experiment, language)
    counts = f"{experiment.repeats}×"
    fields = st.columns(3)
    fields[0].metric(text(language, "Runs per setting", "每组运行次数"), counts)
    analysis_time = median(experiment.analysis_samples_ns) / 1e6
    fields[1].metric(text(language, "Median analysis", "分析中位耗时"), f"{analysis_time:.3g} ms")
    fields[2].metric(text(language, "Experiment wall time", "实验总耗时"), f"{experiment.elapsed_ns / 1e6:.3g} ms")
    st.caption(text(
        language, "The first run supplies the curves and evaluation counts. Timing summaries use all repeats and depend on this machine.",
        "曲线和调用次数来自第一次运行。耗时统计使用全部重复运行，受本机环境影响。",
    ))
    if experiment.reference_note:
        st.caption(experiment.reference_note)
    if result.runs:
        st.subheader(text(language, "Convergence and cost", "收敛与计算成本"))
        choices = tuple(key for key in METRICS if key != "reference_error" or experiment.reference_root is not None)
        metric = st.selectbox(
            text(language, "Convergence metric", "收敛指标"), choices,
            format_func=lambda key: from_labels(language, METRICS, key), key="lab_metric",
        )
        start = perf_counter_ns()
        trace = convergence_figure(
            result, metric=metric, reference_root=experiment.reference_root,
            language=language, dark=dark,
        )
        cost = cost_figure(result, language=language, dark=dark) if st.session_state.get("lab_show_costs", True) else None
        plot_ms = (perf_counter_ns() - start) / 1e6
        if trace is None:
            st.info(text(language, "The recorded traces do not provide this metric.", "记录的迭代轨迹不包含该指标。"))
        _chart(trace, "lab_convergence")
        _chart(cost, "lab_cost")
        st.caption(text(language, f"Figure preparation (excludes browser rendering) · {plot_ms:.3g} ms",
                                f"图表构建耗时（不含浏览器渲染） · {plot_ms:.3g} 毫秒"))
    _exports(experiment, language)
