"""Overview, repository research, and local session settings."""

from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

import streamlit as st

from numerical_lab.root_finding import RootProblem, run_root_experiment
from numerical_lab.visualization import function_figure

from lab_state import EXAMPLES, REPOSITORY, SUBTITLE, load_example, navigate, text

REPO_ROOT = Path(__file__).resolve().parents[1]
CHAPTER = Path("chapters/01-root-finding")
QEB = CHAPTER / "1.4-qeb"
INTELLIGENT = CHAPTER / "1.5-qeb-intelligent"
DOCUMENTS = {
    "chapter": ("1.1–1.3 · Classical methods", "1.1–1.3 · 经典方法", CHAPTER / "README.md"),
    "qeb": ("1.4 · QEB V1.0", "1.4 · QEB V1.0", QEB / "theory.md"),
    "report": ("QEB experimental report", "QEB 实验报告", QEB / "report.md"),
    "refs": ("QEB references", "QEB 参考文献", QEB / "references.md"),
    "intelligent": ("1.5 · Intelligent solver", "1.5 · 智能求解器", INTELLIGENT / "technical.md"),
    "classical_zh": ("Classical methods · Chinese notes", "经典方法 · 中文笔记", CHAPTER / "root_finding_zh.md"),
    "qeb_zh": ("QEB · Chinese theory notes", "QEB · 中文理论笔记", QEB / "theory_zh.md"),
}
LINK = re.compile(r"(?<!!)\[([^]\n]+)\]\(([^)\n]+)\)")
IMAGE = re.compile(r"!\[([^]\n]*)\]\(([^)\n]+)\)")
CHART_CONFIG = {"displaylogo": False, "toImageButtonOptions": {"format": "svg"}}


def overview_page(language, dark):
    intro, preview = st.columns([5, 7], gap="large", vertical_alignment="center")
    with intro:
        subtitle = text(language, SUBTITLE, "数值计算与数学研究实验平台")
        st.html(
            '<section class="lab-hero"><h1>Numerical<br>Methods Lab</h1>'
            f'<p>{subtitle}</p></section>'
        )
        st.button(
            text(language, "Open root-finding workspace", "打开求根工作区"),
            type="primary", on_click=load_example, args=("sqrt2",),
            kwargs={"open_page": True},
        )
        st.markdown(f"[GitHub]({REPOSITORY}) · [Chapter 01]({REPOSITORY}/tree/main/{CHAPTER.as_posix()})")
    with preview:
        with st.container(border=True, key="lab_demo_chart"):
            label = text(language, "Live example", "实时算例")
            st.markdown(f"**{label}** · `x**2 - 2`")
            if "lab_demo" not in st.session_state:
                st.session_state.lab_demo = run_root_experiment(RootProblem("x**2 - 2", "1", "2"))
            example = st.session_state.lab_demo.result
            figure = function_figure(example, language=language, dark=dark)
            if figure is not None:
                figure.update_layout(height=360, margin=dict(l=55, r=24, t=54, b=44))
                st.plotly_chart(figure, theme=None, config=CHART_CONFIG, key="lab_home_plot")
    st.subheader(text(language, "Chapter 01 · Root Finding", "第 01 章 · 求根"))
    cases = (
        ("exp", "Exponential equation", "指数方程"),
        ("cos", "Cosine fixed point", "余弦不动点"),
        ("cusp", "Nonsmooth function", "非光滑函数"),
    )
    for column, (example_id, caption, caption_zh) in zip(st.columns(3), cases):
        formula, lower, upper, _, _ = EXAMPLES[example_id]
        with column, st.container(border=True):
            st.markdown(f"**{text(language, caption, caption_zh)}**")
            st.code(f"{formula}   [{lower}, {upper}]", language=None)
            st.button(
                text(language, "Load example", "载入算例"),
                key=f"overview_{example_id}", width="stretch", on_click=load_example,
                args=(example_id,), kwargs={"open_page": True},
            )


    st.subheader(text(language, "Chapter 02 · Optimization", "第 02 章 · 优化"))
    with st.container(border=True):
        topic, action = st.columns([5, 2], vertical_alignment="center")
        topic.markdown("**" + text(language, "2.1 · Gradient Descent Lab", "2.1 · 梯度下降实验室") + "**")
        action.button(text(language, "Open optimization lab", "打开优化实验室"),
                      key="overview_gradient", on_click=navigate, args=("gradient",), width="stretch")


def _local_target(source, name):
    target = (source.parent / name).resolve() if name else source
    return target if target.is_relative_to(REPO_ROOT) else None


def _read_research(path):
    """Render repository Markdown with usable relative links and local figures."""
    raw = path.read_text(encoding="utf-8")

    def rewrite(match):
        title, destination = match.groups()
        if re.match(r"[a-z]+:", destination) or destination.startswith("#"):
            return match.group(0)
        name, _, fragment = destination.partition("#")
        target = _local_target(path, name)
        if target is None or not target.exists():
            return match.group(0)
        mode = "tree" if target.is_dir() else "blob"
        section = f"#{fragment}" if fragment else ""
        return f"[{title}]({REPOSITORY}/{mode}/main/{target.relative_to(REPO_ROOT).as_posix()}{section})"

    segment = []
    for line in raw.splitlines():
        image = IMAGE.fullmatch(line.strip())
        if image:
            caption, name = image.groups()
            target = _local_target(path, name)
            if target is not None and target.is_file():
                st.markdown("\n".join(segment))
                st.image(str(target), caption=caption, width="stretch")
                segment.clear()
                continue
        segment.append(LINK.sub(rewrite, line))
    if segment:
        st.markdown("\n".join(segment))


def theory_page(language, _dark):
    st.header(text(language, "Theory & research", "理论与研究"))
    st.caption(text(
        language,
        "Read the repository's mathematical assumptions, proofs, reports and references.",
        "直接阅读仓库中的数学假设、证明、实验报告和参考文献。",
    ))
    selected = st.selectbox(
        text(language, "Research document", "研究文档"), tuple(DOCUMENTS),
        format_func=lambda key: text(language, *DOCUMENTS[key][:2]), key="lab_document",
    )
    path = REPO_ROOT / DOCUMENTS[selected][2]
    _read_research(path)


def settings_page(language, _dark):
    st.header(text(language, "Settings", "设置"))
    st.caption(text(
        language,
        "Change the interface language above. Choose Light or Dark in the Streamlit menu (⋮ → Settings → Theme).",
        "在页面上方切换语言。浅色与深色可在 Streamlit 菜单（⋮ → Settings → Theme）中选择。",
    ))
    with st.form("lab_settings"):
        st.subheader(text(language, "Solver defaults", "默认求解参数"))
        left, right = st.columns(2)
        tolerance = left.text_input(
            text(language, "Default absolute tolerance", "默认绝对精度"),
            value=st.session_state.lab_default_tolerance, max_chars=80,
        )
        iterations = right.number_input(
            text(language, "Default maximum iterations", "默认最大迭代次数"),
            min_value=1, max_value=1000, value=st.session_state.lab_default_iterations,
        )
        show_costs = st.checkbox(
            text(language, "Show the evaluation-cost chart", "显示计算成本图"),
            value=st.session_state.get("lab_show_costs", True),
        )
        formats = st.multiselect(
            text(language, "Static figure download formats", "静态图表下载格式"),
            ("pdf", "svg", "png"), format_func=str.upper,
            default=st.session_state.get("lab_figure_formats", ("pdf", "svg", "png")),
        )
        save = st.form_submit_button(text(language, "Apply settings", "应用设置"), type="primary")
    if not save:
        return
    try:
        value = Decimal(tolerance)
        if not value.is_finite() or value <= 0 or not -1000 <= value.adjusted() <= 1000:
            raise ValueError
    except (InvalidOperation, ValueError):
        st.error(text(language, "Enter a positive finite decimal tolerance, such as 1e-8.", "请输入正的有限小数精度，例如 1e-8。"))
        return
    st.session_state.update(
        lab_default_tolerance=tolerance, lab_tolerance=tolerance,
        lab_default_iterations=iterations, lab_iterations=iterations,
        lab_show_costs=show_costs, lab_figure_formats=tuple(formats),
    )
    st.session_state.pop("lab_figure_zip", None)
    st.success(text(language, "Settings applied to this session.", "设置已应用到本次会话。"))
