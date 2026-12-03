/** Responsive SVG plots for the article. All trajectories come from gradient.mjs. */

import { classify, objective, simulate, symmetricSteps } from "../../lib/gradient.mjs";

const BLUE = "var(--blue,#79b8ff)";
const GOLD = "var(--gold,#e4b66f)";
const MUTED = "var(--muted,#aebdce)";
const SURFACE = "var(--bg,#10151d)";
const regimes = {
  stationary: ["Stationary", "静止"],
  monotone: ["Monotone convergence", "单调收敛"],
  one_step: ["One-step convergence", "一步收敛"],
  oscillatory_convergent: ["Oscillatory convergence", "振荡收敛"],
  persistent_oscillation: ["Sustained oscillation", "持续振荡"],
  oscillatory_divergent: ["Oscillatory divergence", "振荡发散"],
};
const stability = {
  asymptotically_stable: ["Globally asymptotically stable", "全局渐近稳定"],
  stable: ["Lyapunov stable", "Lyapunov 稳定"],
  unstable: ["Unstable", "不稳定"],
};
const behaviorNotes = {
  monotone: ["Same sign, shrinking magnitude", "符号不变，幅值减小"],
  one_step: ["Reaches zero in one update", "一步到达零点"],
  oscillatory_convergent: ["Alternating sign, shrinking magnitude", "符号交替，幅值减小"],
  persistent_oscillation: ["Alternating sign, constant magnitude", "符号交替，幅值恒定"],
  oscillatory_divergent: ["Alternating sign, growing magnitude", "符号交替，幅值增大"],
};

export function number(value, precision = 5) {
  if (value === null || value === undefined) return "—";
  return Number(value.toPrecision(precision)).toString();
}

const mark = (label, r) => "<strong>" + label + "</strong> <output>" + number(r) + "</output>";
const note = (body) => "<p>" + body + "</p>";
const text = (zh, en, cn) => zh ? cn : en;
const name = (zh, key) => regimes[key][+zh];
const lineSample = (start, end, count, f) => Array.from({ length: count }, (_, i) => {
  const x = start + (end - start) * i / (count - 1);
  return [x, f(x)];
});

function ticks(lo, hi, count) {
  const each = (hi - lo) / count;
  const power = 10 ** Math.floor(Math.log10(each));
  const step = [1, 2, 2.5, 5, 10].find((m) => m * power >= each) * power;
  const first = Math.ceil(lo / step - 1e-9);
  const length = Math.floor(hi / step + 1e-9) - first + 1;
  return Array.from({ length }, (_, index) => (first + index) * step);
}

function plot({ id, title, xDomain, yDomain, xLabel, yLabel, width = 630, height = 260,
                xTicks, yTicks, draw }) {
  const [x0, x1] = xDomain;
  const [y0, y1] = yDomain;
  const left = 55;
  const right = width - 22;
  const top = 23;
  const bottom = height - 40;
  const sx = (x) => left + (x - x0) / (x1 - x0) * (right - left);
  const sy = (y) => bottom - (y - y0) / (y1 - y0) * (bottom - top);
  const xt = xTicks ?? ticks(x0, x1, width > 465 ? 6 : 4);
  const yt = yTicks ?? ticks(y0, y1, 4);
  const position = (x, y) => [sx(x), sy(y)].map((v) => v.toFixed(2)).join(",");
  const gridX = xt.map((t) => {
    const x = sx(t);
    return '<line class="' + (t === 0 ? "gd-zero" : "gd-grid") + '" x1="' + x +
      '" x2="' + x + '" y1="' + top + '" y2="' + bottom + '"/>' +
      '<text class="gd-axis" text-anchor="middle" x="' + x + '" y="' + (bottom + 16) + '">' + number(t, 3) + '</text>';
  }).join("");
  const gridY = yt.map((t) => {
    const y = sy(t);
    return '<line class="' + (t === 0 ? "gd-zero" : "gd-grid") + '" x1="' + left +
      '" x2="' + right + '" y1="' + y + '" y2="' + y + '"/>' +
      '<text class="gd-axis" text-anchor="end" x="' + (left - 7) + '" y="' + (y + 4) + '">' + number(t, 3) + '</text>';
  }).join("");
  const curve = (points, color, { dash = "", fill = "none", opacity = 1, weight = 2 } = {}) => {
    const segments = [];
    let continuing = false;
    for (const [x, y] of points) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) {
        continuing = false;
        continue;
      }
      segments.push((continuing ? "L" : "M") + position(x, y));
      continuing = true;
    }
    return '<path d="' + segments.join(" ") + '" fill="' + fill + '" opacity="' + opacity +
      '" stroke="' + color + '" stroke-width="' + weight + '" stroke-dasharray="' + dash +
      '" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
  };
  const dot = (x, y, color, radius = 4, hollow = false) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return "";
    return '<circle cx="' + sx(x) + '" cy="' + sy(y) + '" r="' + radius +
      '" fill="' + (hollow ? SURFACE : color) + '" stroke="' + (hollow ? color : SURFACE) +
      '" stroke-width="1.4" vector-effect="non-scaling-stroke"/>';
  };
  const arrow = (xa, ya, xb, yb) => {
    if (xa === xb && ya === yb) return "";
    return '<path d="M' + position(xa, ya) + ' L' + position(xb, yb) +
      '" stroke="' + GOLD + '" stroke-width="2" marker-end="url(#arrow-' + id + ')"/>';
  };
  const label = (x, y, words, color = MUTED, align = "middle") =>
    '<text class="gd-axis" x="' + sx(x) + '" y="' + sy(y) + '" dy="-6" text-anchor="' +
    align + '" style="fill:' + color + '">' + words + '</text>';
  const area = (points, color, opacity = 0.13) =>
    curve([...points, points[0]], "none", { fill: color, opacity });
  return '<svg role="img" focusable="false" viewBox="0 0 ' + width + ' ' + height +
    '" xmlns="http://www.w3.org/2000/svg"><title>' + title + '</title><defs><clipPath id="' + id +
    '"><rect x="' + left + '" y="' + top + '" width="' + (right - left) + '" height="' + (bottom - top) +
    '"/></clipPath><marker id="arrow-' + id +
    '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">' +
    '<path d="M0 0L10 5L0 10z" fill="' + GOLD + '"/></marker></defs>' + gridX + gridY +
    '<path d="M' + left + ' ' + top + 'V' + bottom + 'H' + right +
    '" fill="none" stroke="var(--line,#354153)"/><g clip-path="url(#' + id + ')">' +
    draw({ curve, dot, arrow, label, area }) + '</g><text class="gd-axis" text-anchor="middle" x="' +
    ((left + right) / 2) + '" y="' + (height - 5) + '">' + xLabel +
    '</text><text class="gd-axis" x="' + left + '" y="13">' + yLabel + '</text></svg>';
}

function panel(svg, title, subtitle = "") {
  return '<figure class="gd-panel">' + svg + '<figcaption><strong>' + title +
    '</strong>' + subtitle + '</figcaption></figure>';
}

function readoutOf(model, zh) {
  const boundary = { "1": "stationary", "0": "one_step", "-1": "persistent_oscillation" }[number(model.r)];
  const displayRoundsToBoundary = boundary !== undefined && model.regime !== boundary;
  return note('<strong>' + name(zh, model.regime) + '</strong> · ' +
    mark("r =", model.r) + " · " + mark("q =", model.q)) + (displayRoundsToBoundary
    ? note(text(zh, "The displayed r rounds to a boundary. Classification uses the exact product of the stored inputs.",
      "屏幕显示的 r 舍入到了边界。行为分类采用输入浮点值的精确乘积。")) : "");
}

function sampleTrajectory(a, eta, x0, count) {
  return simulate(a, eta, x0, count).records;
}

function gradient({ x }, { zh, id, width }) {
  const slope = 2 * x;
  const y = x * x;
  const arrowY = -1.4;
  const direction = x - Math.sign(slope) * 0.67;
  const svg = plot({
    id, title: text(zh, "Parabola and tangent with the negative-gradient direction on the x-axis", "抛物线、切线及沿横轴的负梯度方向"),
    width, xDomain: [-3.1, 3.1], yDomain: [-2.55, 10.0], xLabel: "x", yLabel: "f(x)",
    draw: ({ curve, dot, arrow, label }) =>
      curve(lineSample(-3.1, 3.1, 85, (z) => z * z), BLUE) +
      curve([[-3.1, y + slope * (-3.1 - x)], [3.1, y + slope * (3.1 - x)]], MUTED, { dash: "5 5" }) +
      dot(0, 0, BLUE, 5, true) +
      dot(x, y, GOLD, 5.5) +
      (slope !== 0 ? arrow(x, arrowY, direction, arrowY) + label((x + direction) / 2, arrowY, "−f′(x)", GOLD) : ""),
  });
  return { svg, readout: note(mark("x =", x) + " · " + mark("f′(x) =", slope) + " · " +
    mark("−f′(x) =", -slope)) + note(text(zh,
      "Dashed line: tangent. The gold arrow is drawn parallel to x and shows direction only.",
      "虚线是切线。金色箭头平行于横轴，指示自变量该朝哪个方向更新。")) };
}

function replay({ a, eta, x0 }, { zh, id, width, step }) {
  const result = simulate(a, eta, x0, 14);
  const rows = result.records;
  const shown = Math.min(rows.length - 1, step);
  const current = rows[shown];
  const next = rows[shown + 1];
  const visible = rows.slice(0, shown + 2);
  const radius = Math.max(1, ...visible.map((row) => Math.abs(row.x))) * 1.18;
  const peak = objective(a, radius) ?? 1;
  const arrowY = -0.09 * peak;
  const svg = plot({
    id, title: text(zh, "Gradient descent iterates on a scalar quadratic", "一元二次函数上的梯度下降轨迹"),
    width, height: 286, xDomain: [-radius, radius], yDomain: [-.19 * peak, 1.09 * peak],
    xLabel: "x", yLabel: "f(x)",
    draw: ({ curve, dot, arrow }) =>
      curve(lineSample(-radius, radius, 121, (x) => objective(a, x)), BLUE) + dot(0, 0, BLUE, 6, true) +
      rows.slice(0, shown).map((row) => dot(row.x, row.loss, MUTED, 3.7, true)).join("") +
      (next ? dot(next.x, next.loss, GOLD, 5, true) + arrow(current.x, arrowY, next.x, arrowY) : "") +
      dot(current.x, current.loss, GOLD, 6),
  });
  const movement = current.delta === null ? "—" : (current.delta < 0 ? "− " : "+ ") + number(Math.abs(current.delta));
  let readout = note(mark("k =", shown) + " / " + (rows.length - 1) + " · " +
    mark("xₖ =", current.x) + " · " + mark("f′(xₖ) =", current.gradient) + " · " +
    mark("Δx =", current.delta));
  if (next) {
    readout += note('<output>x' + (shown + 1) + " ≈ " + number(current.x) + " " + movement + " ≈ " +
      number(next.x) + '</output> · ' + mark("f(xₖ) =", current.loss) + " → " +
      mark("f(xₖ₊₁) =", next.loss));
  }
  readout += readoutOf(result, zh) + note(text(zh, "The open gold point is the next state. The blue ring marks x* = 0. The axes rescale as needed.",
    "金色圆环是下一状态，蓝色圆环标出最小点 x* = 0。图域随可见迭代点调整。"));
  if (result.stopReason === "nonfinite") readout += note(text(zh,
    "An operation exceeded floating-point range. Playback ends at the final recorded state.",
    "运算超出浮点数范围。回放在最后一个已记录状态结束。"));
  return { svg, readout, limit: rows.length - 1 };
}

function miniTrace(rows, key, options) {
  const { id, title, zh, domain, color = BLUE, other, current = rows.length - 1 } = options;
  const first = rows.slice(0, current + 1);
  const second = other?.slice(0, current + 1);
  return plot({
    id, title, width: 284, height: 174, xDomain: [0, rows.length - 1], yDomain: domain,
    xLabel: text(zh, "Iteration k", "迭代 k"), yLabel: title,
    xTicks: [0, Math.floor((rows.length - 1) / 2), rows.length - 1],
    draw: (primitives) => {
      const drawSeries = (list, hue, dash, hollow) =>
        primitives.curve(list.map((row) => [row.k, row[key]]), hue, { dash }) +
        list.map((row) => primitives.dot(row.k, row[key], hue, 2.8, hollow)).join("");
      return drawSeries(first, color, "", false) + (second ? drawSeries(second, GOLD, "4 3", true) : "");
    },
  });
}

function behaviors({ k }, { zh, id }) {
  const rates = [.25, .5, .75, 1, 1.1];
  const results = rates.map((eta) => simulate(2, eta, 2, 8));
  const max = Math.max(...results.flatMap(({ records }) => records.map((row) => Math.abs(row.x))));
  const svg = results.map((result, i) => {
    const label = name(zh, result.regime);
    const chart = miniTrace(result.records, "x", {
      id: id + "-" + i, title: "xₖ", zh, domain: [-max * 1.1, max * 1.1],
      color: i < 2 ? BLUE : GOLD, current: k,
    });
    return panel(chart, label, "η = " + number(rates[i]) + " · r = " + number(result.r) + " · " +
      behaviorNotes[result.regime][+zh]);
  }).join("");
  return { svg, readout: note(text(zh, "Common axes for all five runs · a = 2 · x₀ = 2",
    "五组实验共用同一坐标尺度 · a = 2 · x₀ = 2")) };
}

function landscape({ a, eta }, { zh, id, width }) {
  const optimum = 1 / a;
  const boundary = 2 / a;
  const end = Math.max(2.45 / a, eta * 1.14);
  const maximum = Math.max(1.35, Math.abs(1 - a * end) * 1.13);
  const model = classify(a, eta);
  const svg = plot({
    id, title: text(zh, "Contraction factor versus learning rate", "学习率与收缩因子的关系"),
    width, xDomain: [0, end], yDomain: [0, maximum], xLabel: "η", yLabel: "q = |1 − ηa|",
    draw: ({ curve, dot, area }) =>
      area([[0, 0], [optimum, 0], [optimum, maximum], [0, maximum]], BLUE, .11) +
      area([[optimum, 0], [boundary, 0], [boundary, maximum], [optimum, maximum]], BLUE, .21) +
      area([[boundary, 0], [end, 0], [end, maximum], [boundary, maximum]], GOLD, .08) +
      curve([[0, 1], [end, 1]], MUTED, { dash: "5 5", weight: 1 }) +
      curve([[optimum, 0], [optimum, maximum]], BLUE, { dash: "3 5", weight: 1 }) +
      curve([[boundary, 0], [boundary, maximum]], GOLD, { dash: "3 5", weight: 1 }) +
      curve([[0, 1], [optimum, 0], [end, Math.abs(1 - a * end)]], BLUE, { weight: 2.5 }) +
      dot(eta, model.q, GOLD, 5.5),
  });
  return { svg, readout: readoutOf(model, zh) + note(mark("η* = 1/a =", optimum) + " · " +
    mark("η = 2/a =", boundary) + " · " + text(zh, "Dashed horizontal: q = 1.", "横向虚线标出 q = 1。")) +
    note(text(zh, "Left to right: monotone convergence, oscillatory convergence, divergence.",
      "从左到右依次为单调收敛、振荡收敛和发散区域。")) };
}

function phase({ a, eta }, { zh, id, width }) {
  const x = lineSample(.45, 4.35, 130, (v) => 1 / v);
  x.push([a, 1 / a]);
  x.sort((left, right) => left[0] - right[0]);
  const upper = x.map(([v, lower]) => [v, 2 * lower]);
  const max = 4.5;
  const model = classify(a, eta);
  const svg = plot({
    id, title: text(zh, "Curvature and step-size stability regions", "曲率与学习率的稳定性区域图"),
    width, height: 290, xDomain: [.45, 4.35], yDomain: [0, max], xLabel: "a", yLabel: "η",
    draw: ({ curve, dot, area }) =>
      area([[.45, 0], [4.35, 0], ...x.slice().reverse()], BLUE, .12) +
      area([...x, ...upper.slice().reverse()], BLUE, .27) +
      area([...upper, [4.35, max], [.45, max]], GOLD, .11) +
      curve(x, BLUE, { weight: 1.5 }) + curve(upper, GOLD, { dash: "5 4", weight: 1.6 }) +
      curve([[.45, 0], [4.35, 0]], MUTED, { weight: 1.5 }) + dot(a, eta, GOLD, 5.5),
  });
  return { svg, readout: readoutOf(model, zh) + note(text(zh,
    "Bottom edge η = 0: stationary. Blue curve η = 1/a: one step. Dashed gold curve η = 2/a: sustained oscillation.",
    "底边 η = 0 时状态静止。蓝色 η = 1/a 为一步收敛。金色虚线 η = 2/a 为持续振荡。")) +
    note(text(zh, "Inside the lower region: monotone. Between the curves: damped oscillation. Above: divergence.",
      "蓝线下方为单调收敛，两线之间为振荡收敛，金线以上为振荡发散。")) };
}

function pair({ a, x0, alpha }, { zh, id, step }) {
  const [one, two] = symmetricSteps(a, alpha);
  const left = sampleTrajectory(a, one, x0, 12);
  const right = sampleTrajectory(a, two, x0, 12);
  const limit = Math.min(left.length, right.length) - 1;
  const shown = Math.min(limit, step);
  const boundX = Math.max(Math.abs(x0) * 1.07, .5);
  const boundF = Math.max(left[0].loss * 1.09, .12);
  const panels = [
    ["x", "xₖ", text(zh, "Signed state", "带符号状态"), [-boundX, boundX]],
    ["error", "|xₖ|", text(zh, "Absolute error", "绝对误差"), [0, boundX]],
    ["loss", "f(xₖ)", text(zh, "Objective value", "目标函数值"), [0, boundF]],
  ];
  const svg = panels.map(([field, label, title, domain], index) => panel(
    miniTrace(left, field, { id: id + "-" + index, title: label, zh, domain, other: right, current: shown }), title,
  )).join("");
  const p = left[shown];
  const q = right[shown];
  return {
    svg, limit, readout: note(mark("k =", shown) + " / " + limit + " · " + mark("η₁ =", one) +
      " · " + mark("η₂ =", two) + " · " + mark("α =", alpha)) + note(text(zh,
      "Blue solid: smaller η. Gold dashed: larger η.", "蓝色实线为较小步长，金色虚线为较大步长。")) +
      note(mark("xₖ⁽¹⁾ =", p.x) + " · " + mark("xₖ⁽²⁾ =", q.x) + " · " +
        mark(text(zh, "Measured loss difference =", "实测损失差 ="), Math.abs(p.loss - q.loss), 5)),
  };
}

function unitCircle(r, zh) {
  const radius = Math.max(1.25, Math.abs(r) + .16);
  const centerX = 142;
  const centerY = 77;
  const unit = 60 / radius;
  const dotX = centerX + r * unit;
  return '<svg role="img" focusable="false" viewBox="0 0 284 174"><title>' +
    text(zh, "Real multiplier r in the complex plane", "复平面上的实数迭代系数 r") +
    '</title><circle cx="' + centerX + '" cy="' + centerY + '" r="' + unit +
    '" fill="' + BLUE + '" fill-opacity=".09" stroke="' + BLUE +
    '" stroke-width="1.4"/><line class="gd-zero" x1="28" x2="256" y1="77" y2="77"/>' +
    '<line class="gd-zero" x1="142" x2="142" y1="17" y2="137"/>' +
    '<text class="gd-axis" x="150" y="23">Im</text><text class="gd-axis" x="254" y="70">Re</text>' +
    '<text class="gd-axis" text-anchor="middle" x="' + (centerX - unit) + '" y="94">−1</text>' +
    '<text class="gd-axis" text-anchor="middle" x="' + (centerX + unit) + '" y="94">1</text>' +
    '<circle cx="' + dotX + '" cy="77" r="5" fill="' + GOLD + '" stroke="' + SURFACE + '" stroke-width="1.5"/>' +
    '<text class="gd-axis" text-anchor="middle" x="142" y="153">|z| = 1</text></svg>';
}

function control({ eta, k }, { zh, id }) {
  const result = simulate(2, eta, 2, 8);
  const rows = result.records;
  const stateMax = Math.max(...rows.map((row) => Math.abs(row.x))) * 1.1;
  const energyMax = Math.max(...rows.map((row) => row.loss)) * 1.1;
  const svg = panel(unitCircle(result.r, zh), text(zh, "Multiplier on the real axis", "实轴上的迭代系数")) +
    panel(miniTrace(rows, "x", { id: id + "-state", title: "xₖ", zh, domain: [-stateMax, stateMax], current: k }),
      text(zh, "State trajectory", "状态轨迹")) +
    panel(miniTrace(rows, "loss", { id: id + "-energy", title: "V(xₖ)", zh, domain: [0, energyMax], current: k, color: GOLD }),
      text(zh, "Lyapunov function", "Lyapunov 函数"));
  const difference = k === 0 ? null : rows[k].loss - rows[k - 1].loss;
  return { svg, readout: readoutOf(result, zh) + note('<strong>' + stability[result.stability][+zh] +
    '</strong> · ' + mark("xₖ =", rows[k].x) + " · " + mark("V(xₖ) =", rows[k].loss) +
    " · " + mark("ΔV =", difference)) + note(text(zh, "Fixed curvature a = 2 and start x₀ = 2.",
      "固定曲率 a = 2，初值 x₀ = 2。")) };
}

export const renderers = { gradient, replay, behaviors, landscape, phase, pair, control };
