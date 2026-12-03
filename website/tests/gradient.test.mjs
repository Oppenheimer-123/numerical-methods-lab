import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { classify, simulate, symmetricSteps } from "../src/lib/gradient.mjs";

const suite = JSON.parse(
  readFileSync(new URL("../src/data/gradient-benchmarks.json", import.meta.url), "utf8"),
);

function sameNumber(actual, expected, label) {
  // Both +0 and -0 are the same position, error or update magnitude.
  assert.ok(actual === expected, label + ": " + actual + " vs " + expected);
}

describe("Independent Python trajectory fixtures", () => {
  for (const { name, inputs, expected } of suite.cases) {
    test(name, () => {
      const { a, eta, x0, iterations, tolerance } = inputs;
      const classified = classify(a, eta);
      const actual = simulate(a, eta, x0, iterations, tolerance);
      for (const field of ["regime", "stability", "r", "q"]) {
        sameNumber(classified[field], expected[field], field);
        sameNumber(actual[field], expected[field], field);
      }
      assert.equal(actual.actualIterations, expected.actualIterations);
      assert.equal(actual.stopReason, expected.stopReason);
      assert.equal(actual.records.length, expected.records.length);
      for (const [i, reference] of expected.records.entries()) {
        const observed = actual.records[i];
        for (const field of ["k", "x", "gradient", "delta", "error", "loss"]) {
          sameNumber(observed[field], reference[field], "iteration " + i + " " + field);
        }
      }
    });
  }
});

describe("Recommended first hits", () => {
  const cases = suite.experiments.recommended_thresholds;
  assert.deepEqual(cases.map((row) => row.theoretical_first_hit), [132, 49, 20, 1, 20, 49, 132]);
  for (const reference of cases) {
    test(String(reference.eta), () => {
      const { a, eta, x0, horizon, tolerance } = reference;
      const run = simulate(a, eta, x0, horizon, tolerance);
      assert.equal(run.actualIterations, reference.actual_first_hit);
      assert.equal(run.records.length, horizon + 1);
    });
  }
});

describe("Symmetric steps", () => {
  for (const { a, alpha, etas } of suite.symmetric_steps) {
    test("a=" + a + " alpha=" + alpha, () => {
      const actual = symmetricSteps(a, alpha);
      sameNumber(actual[0], etas[0], "lower step");
      sameNumber(actual[1], etas[1], "upper step");
      assert.equal(classify(a, actual[0]).regime, "monotone");
      assert.equal(classify(a, actual[1]).regime, "oscillatory_convergent");
    });
  }
  test("dyadic construction retains loss while alternating states", () => {
    const [first, second] = symmetricSteps(2, 0.5).map((eta) => simulate(2, eta, 2, 10));
    for (const [i, p] of first.records.entries()) {
      const q = second.records[i];
      sameNumber(p.x, i % 2 ? -q.x : q.x, "signed state");
      sameNumber(p.loss, q.loss, "loss");
      sameNumber(p.error, q.error, "error");
    }
  });
});

describe("Invalid inputs", () => {
  for (const [label, inputs] of [
    ["zero curvature", [0, 0.2, 1]],
    ["negative steps", [1, -0.1, 1]],
    ["nonfinite curvature", [Infinity, 0.2, 1]],
    ["nonfinite initial point", [1, 0.2, NaN]],
    ["boolean step", [1, true, 1]],
    ["non-integer horizon", [1, 0.2, 1, 2.1]],
    ["excessive horizon", [1, 0.2, 1, 10001]],
    ["zero tolerance", [1, 0.2, 1, 5, 0]],
  ]) {
    test(label, () => assert.throws(() => simulate(...inputs), RangeError));
  }
  test("no distinct representable symmetric pair", () => {
    assert.throws(() => symmetricSteps(1, Number.MIN_VALUE), RangeError);
  });
});
