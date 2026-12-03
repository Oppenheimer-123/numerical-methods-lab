/** Shared controller for the article's seven SVG demonstrations. */

import { number, renderers } from "./gradient-charts.mjs";

let nextId = 0;

class GradientDemo extends HTMLElement {
  connectedCallback() {
    if (this.mounted) return;
    this.mounted = true;
    const kind = this.dataset.kind;
    this.renderer = renderers[kind];
    this.key = "gd-" + nextId;
    nextId += 1;
    this.zh = this.dataset.lang === "zh";
    this.step = kind === "pair" ? 3 : 0;
    this.limit = 0;
    this.timer = null;
    this.width = this.clientWidth < 490 ? 400 : 660;
    this.parameters = [...this.querySelectorAll("[data-param]")];
    this.values = Object.fromEntries([...this.querySelectorAll("[data-value]")]
      .map((output) => [output.dataset.value, output]));
    this.buttons = Object.fromEntries([...this.querySelectorAll("[data-action]")]
      .map((button) => [button.dataset.action, button]));
    this.figures = this.querySelector("[data-figures]");
    this.readout = this.querySelector("[data-readout]");

    this.listeners = new AbortController();
    const listenerOptions = { signal: this.listeners.signal };
    this.addEventListener("input", (event) => {
      if (event.target.dataset.param === "speed") {
        if (this.timer !== null) this.play();
        return;
      }
      this.step = 0;
      this.pause();
      this.render();
    }, listenerOptions);
    this.addEventListener("click", (event) => {
      const action = event.target.closest("[data-action]")?.dataset.action;
      if (!action) return;
      if (action === "play") {
        if (this.step >= this.limit) this.step = 0;
        this.play();
      } else {
        this.pause();
        if (action === "previous") this.step = Math.max(0, this.step - 1);
        if (action === "next") this.step = Math.min(this.limit, this.step + 1);
        if (action === "reset") this.step = 0;
        this.render();
      }
    }, listenerOptions);
    this.observer = new ResizeObserver(([entry]) => {
      const width = entry.contentRect.width < 490 ? 400 : 660;
      if (width !== this.width) {
        this.width = width;
        this.render();
      }
    });
    this.observer.observe(this);
    this.render();
  }

  disconnectedCallback() {
    this.pause();
    this.observer?.disconnect();
    this.listeners?.abort();
    this.mounted = false;
  }

  currentParameters() {
    return Object.fromEntries(this.parameters.map((input) => [input.dataset.param, Number(input.value)]));
  }

  play() {
    this.pause();
    this.timer = window.setInterval(() => {
      this.step = Math.min(this.limit, this.step + 1);
      if (this.step >= this.limit) this.pause();
      this.render();
    }, this.currentParameters().speed);
    this.render();
  }

  pause() {
    if (this.timer !== null) window.clearInterval(this.timer);
    this.timer = null;
  }

  render() {
    const input = this.currentParameters();
    for (const [field, value] of Object.entries(input)) {
      if (this.values[field]) this.values[field].value = number(value);
    }
    const graph = this.renderer(input, {
      zh: this.zh, id: this.key, width: this.width, step: this.step,
    });
    this.limit = graph.limit ?? 0;
    this.figures.innerHTML = graph.svg;
    this.readout.innerHTML = graph.readout;
    if (this.buttons.play) {
      this.buttons.play.disabled = this.timer !== null || this.limit === 0;
      this.buttons.pause.disabled = this.timer === null;
      this.buttons.previous.disabled = this.step === 0;
      this.buttons.next.disabled = this.step >= this.limit;
      this.buttons.reset.disabled = this.step === 0 && this.timer === null;
    }
  }
}

if (!customElements.get("gradient-demo")) customElements.define("gradient-demo", GradientDemo);
