"""Shared UI copy and session defaults for the local lab."""

import streamlit as st

REPOSITORY = "https://github.com/Oppenheimer-123/numerical-methods-lab"
SUBTITLE = "Interactive Scientific Computing & Mathematical Research Platform"

EXAMPLES = {
    "sqrt2": ("x**2 - 2", "1", "2", "Square root of 2", "平方根"),
    "exp": ("exp(x) - 2", "0", "1", "Exponential equation", "指数方程"),
    "cos": ("cos(x) - x", "0", "1", "Cosine fixed point", "余弦不动点"),
    "log": ("log(x) - 1", "1", "4", "Logarithmic equation", "对数方程"),
    "multiple": ("x**3", "-1", "2", "Triple root", "三重根"),
    "cusp": ("abs(x) - 1", "0", "2", "Absolute-value cusp", "绝对值尖点"),
    "pole": ("1/x", "-1", "1", "Pole inside the interval", "区间内有极点"),
}
PAGES = {
    "overview": ("Overview", "首页"),
    "solve": ("Root Finding", "求根"),
    "gradient": ("Gradient Descent", "梯度下降"),
    "analysis": ("Analysis", "数学分析"),
    "experiments": ("Experiments", "数值实验"),
    "theory": ("Theory", "理论研究"),
    "settings": ("Settings", "设置"),
}
METHODS = {
    "auto": ("Auto", "自动选择"),
    "qeb": ("QEB", "QEB"),
    "bisection": ("Bisection", "二分法"),
    "newton": ("Newton", "牛顿法"),
    "compare": ("Compare", "多算法对照"),
    "certified": ("Certified", "严格认证"),
    "qeb_certified": ("Exact rational QEB", "精确有理数 QEB"),
    "exact_endpoint": ("Exact endpoint", "精确端点根"),
}

REASONS = {
    "interval_tolerance": ("Interval tolerance reached", "达到区间精度"),
    "width_tolerance": ("Exact width tolerance reached", "达到严格区间精度"),
    "computed_zero": ("Zero verified at evaluated point", "已复核计算点为零"),
    "computed_zero_unverified": ("Rounded zero could not be verified", "浮点零未通过复核"),
    "numeric_interval_unverified": ("Final interval could not be verified", "最终区间未通过复核"),
    "exact_endpoint": ("Proved endpoint root", "端点已证明是根"),
    "exact_root": ("Exact root", "精确根"),
    "continuity_disproved": ("The function is not continuous on the interval", "函数在区间上不连续"),
    "continuity_unknown": ("Continuity on the interval is unresolved", "区间连续性暂无法确定"),
    "bracket_disproved": ("Endpoints do not have strict opposite signs", "端点未严格异号"),
    "bracket_unknown": ("An endpoint sign is unresolved", "暂无法确定端点符号"),
    "endpoint_numeric_sign_mismatch": ("Float endpoint disagrees with proved sign", "浮点端点值与已证明的符号不符"),
    "no_binary64_interval_or_tolerance": ("Interval or tolerance cannot be represented in binary64", "区间或精度无法用双精度表示"),
    "binary64_range": ("Input exceeds binary64 range", "输入超出双精度范围"),
    "unsupported_certification": ("Certification is limited to rational polynomials", "严格认证限于有理系数多项式"),
    "numeric_expression_unavailable": ("A float function could not be constructed", "无法构造浮点函数"),
    "newton_left_proved_interval": ("Newton step left the proved interval", "牛顿迭代点离开已证明的区间"),
    "step_and_residual_tolerance": ("Newton step and residual tolerance reached", "达到牛顿步长和残差阈值"),
    "max_iter": ("Iteration limit reached", "达到最大迭代次数"),
    "no_eligible_methods": ("No selected method meets the proved conditions", "所选算法均不满足已证明的条件"),
    "newton_unavailable": ("Newton requires a proved derivative", "牛顿法需要已证明的导数条件"),
    "numerical_error": ("Numerical evaluation failed", "数值计算失败"),
}
STATUSES = {
    "proved": ("Proved", "已证明"),
    "disproved": ("Disproved", "已否定"),
    "unknown": ("Unknown", "暂无法确定"),
}
FIELDS = {
    "lab_example": "sqrt2",
    "lab_page": "overview",
    "lab_expression": EXAMPLES["sqrt2"][0],
    "lab_lower": EXAMPLES["sqrt2"][1],
    "lab_upper": EXAMPLES["sqrt2"][2],
    "lab_mode": "auto",
    "lab_methods": ["bisection", "newton", "qeb"],
    "lab_initial": "",
    "lab_reference": "",
    "lab_repeats": 1,
}

def text(language, english, chinese):
    return chinese if language == "zh" else english

def from_labels(language, labels, key):
    return text(language, *labels.get(key, (key.replace("_", " "), key)))

def init_state():
    st.session_state.setdefault("lab_default_tolerance", "1e-8")
    st.session_state.setdefault("lab_default_iterations", 100)
    for key, value in FIELDS.items():
        st.session_state[key] = st.session_state.get(key, value)
    st.session_state.lab_tolerance = st.session_state.get("lab_tolerance", st.session_state.lab_default_tolerance)
    st.session_state.lab_iterations = st.session_state.get("lab_iterations", st.session_state.lab_default_iterations)

def navigate(page):
    st.session_state.lab_page = page

def load_example(case, *, open_page=False):
    formula, lower, upper, _, _ = EXAMPLES[case]
    st.session_state.update(
        lab_expression=formula,
        lab_lower=lower,
        lab_upper=upper,
        lab_initial="",
        lab_reference="",
    )
    if open_page:
        st.session_state.lab_example = case
        st.session_state.lab_mode = "auto"
        navigate("solve")
