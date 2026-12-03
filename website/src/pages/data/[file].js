import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const repo = resolve(process.cwd(), '..');
const chapter = 'chapters/02-optimization/2.1-gradient-descent';
const files = {
  'gradient_descent.py': 'src/numerical_lab/gradient_descent.py',
  'run_experiments.py': `${chapter}/run_experiments.py`,
  'iteration_trace.csv': `${chapter}/results/iteration_trace.csv`,
  'thresholds.csv': `${chapter}/results/thresholds.csv`,
  'summary.json': `${chapter}/results/summary.json`,
  'mathematical-foundations.md': `${chapter}/mathematical-foundations.md`,
  'study-notes-zh.md': `${chapter}/study-notes-zh.md`,
  'dynamic_behaviors.svg': `${chapter}/figures/dynamic_behaviors.svg`,
  'contraction_factor.svg': `${chapter}/figures/contraction_factor.svg`,
  'stability_regions.svg': `${chapter}/figures/stability_regions.svg`,
  'same_loss.svg': `${chapter}/figures/same_loss.svg`,
  'gradient_descent.gif': `${chapter}/figures/gradient_descent.gif`,
  'gradient-descent-report.pdf': `${chapter}/report/gradient-descent-report.pdf`,
  'gradient-descent-report.tex': `${chapter}/report/main.tex`,
};

export function getStaticPaths() {
  return Object.entries(files).map(([file, source]) => ({ params: { file }, props: { source } }));
}

export async function GET({ props }) {
  return new Response(await readFile(resolve(repo, props.source)));
}
