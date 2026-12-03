/** Binary64 implementation of the Chapter 02 scalar-quadratic experiment. */

const bits = new DataView(new ArrayBuffer(8));
const fractionMask = (1n << 52n) - 1n;
const maxIterations = 10_000;

function finite(name, value) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new RangeError(name + " must be a finite real number.");
  }
}

function parameters(a, eta) {
  finite("a", a);
  finite("eta", eta);
  if (a <= 0 || eta < 0) {
    throw new RangeError("a must be positive and eta must be nonnegative.");
  }
}

function dyadic(value) {
  bits.setFloat64(0, Math.abs(value));
  const word = bits.getBigUint64(0);
  const exponent = Number((word >> 52n) & 0x7ffn);
  const n = exponent === 0 ? word & fractionMask : (1n << 52n) | (word & fractionMask);
  return [n, exponent === 0 ? -1074 : exponent - 1075];
}

function bitLength(n) {
  return n.toString(2).length;
}

// Round n/d * 2**e directly, including ties and subnormals.
function rounded(n, d, e) {
  if (n === 0n) return 0;
  const sign = n < 0n ? -1 : 1;
  if (n < 0n) n = -n;
  const guess = bitLength(n) - bitLength(d);
  const below = guess >= 0 ? n < (d << BigInt(guess)) : (n << BigInt(-guess)) < d;
  const exponent = Math.max(-1074, e + guess - Number(below) - 52);
  const shift = e - exponent;
  if (shift >= 0) n <<= BigInt(shift);
  else d <<= BigInt(-shift);
  let significand = n / d;
  const twiceRemainder = 2n * (n % d);
  if (twiceRemainder > d || (twiceRemainder === d && significand % 2n === 1n)) {
    significand += 1n;
  }
  const value = sign * Number(significand) * 2 ** exponent;
  return available(value);
}

function available(value) {
  return Number.isFinite(value) ? value : null;
}

function onePlus(n, exponent) {
  if (exponent >= 0) return [1n + (n << BigInt(exponent)), 0];
  return [(1n << BigInt(-exponent)) + n, exponent];
}

/** Classify using the exact product of the supplied binary64 inputs. */
export function classify(a, eta) {
  parameters(a, eta);
  if (eta === 0) return { regime: "stationary", stability: "stable", r: 1, q: 1 };
  const [aPart, aPower] = dyadic(a);
  const [etaPart, etaPower] = dyadic(eta);
  const [numerator, power] = onePlus(-aPart * etaPart, aPower + etaPower);
  const negativeUnit = -(1n << BigInt(-power));
  let regime;
  let stability = "asymptotically_stable";
  if (numerator > 0n) regime = "monotone";
  else if (numerator === 0n) regime = "one_step";
  else if (numerator > negativeUnit) regime = "oscillatory_convergent";
  else if (numerator === negativeUnit) {
    regime = "persistent_oscillation";
    stability = "stable";
  } else {
    regime = "oscillatory_divergent";
    stability = "unstable";
  }
  const r = rounded(numerator, 1n, power);
  return { regime, stability, r, q: r === null ? null : Math.abs(r) };
}

function frexp(value) {
  const [part, exponent] = dyadic(value);
  const width = bitLength(part);
  return [Number(part) / 2 ** width, exponent + width];
}

/** Finite objective value, or null for a result outside the binary64 range. */
export function objective(a, x) {
  if (x === 0) return 0;
  const [aPart, aPower] = frexp(a);
  const [xPart, xPower] = frexp(x);
  const [part, exponent] = dyadic(0.5 * aPart * xPart * xPart);
  return rounded(part, 1n, exponent + aPower + 2 * xPower);
}

/** Execute actual binary64 updates independently of the closed-form solution. */
export function simulate(a, eta, x0, iterations = 20, tolerance = 1e-8) {
  const model = classify(a, eta);
  finite("x0", x0);
  finite("tolerance", tolerance);
  if (!Number.isInteger(iterations) || iterations < 0 || iterations > maxIterations || tolerance <= 0) {
    throw new RangeError("Use a positive tolerance and an iteration count from 0 to 10000.");
  }
  const records = [];
  let actualIterations = null;
  let stopReason = "iteration_limit";
  let x = x0;
  for (let k = 0; k <= iterations; k += 1) {
    const error = Math.abs(x);
    if (actualIterations === null && error <= tolerance) actualIterations = k;
    const gradient = available(a * x);
    const loss = objective(a, x);
    const delta = gradient !== null && loss !== null && k < iterations
      ? available(-eta * gradient) : null;
    const next = delta === null ? null : available(x + delta);
    records.push({ k, x, gradient, delta, loss, error });
    if (gradient === null || loss === null || (k < iterations && next === null)) {
      stopReason = "nonfinite";
      break;
    }
    if (next !== null) x = next;
  }
  return { ...model, records, actualIterations, stopReason };
}

/** Convert the exact pair (1 ± alpha) / a to two usable binary64 rates. */
export function symmetricSteps(a, alpha) {
  parameters(a, 0);
  finite("alpha", alpha);
  if (alpha <= 0 || alpha >= 1) throw new RangeError("alpha must be between zero and one.");
  const [part, power] = dyadic(alpha);
  const [aPart, aPower] = dyadic(a);
  const steps = [-part, part].map((signed) => {
    const [numerator, exponent] = onePlus(signed, power);
    return rounded(numerator, aPart, exponent - aPower);
  });
  if (steps[0] === null || steps[1] === null
      || classify(a, steps[0]).regime !== "monotone"
      || classify(a, steps[1]).regime !== "oscillatory_convergent") {
    throw new RangeError("The distinct convergent steps cannot both be represented.");
  }
  return steps;
}
