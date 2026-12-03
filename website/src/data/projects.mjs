import { ARTICLE_ROUTE, REPO, ROOT_LAB, ROOT_ROUTE } from '../lib/site.mjs';

const chapter01 = `${REPO}/tree/main/chapters/01-root-finding`;

export const projects = [
  {
    id: 'roots',
    chapter: '01',
    title: ['Root Finding', '非线性方程求根'],
    summary: [
      'Bisection, Newton’s method, QEB, and intelligent root-finding. See how bracket guarantees and local convergence complement each other.',
      '从二分法和牛顿法到 QEB 与智能求根，理解区间保证与局部收敛各自提供了什么。',
    ],
    route: ROOT_ROUTE,
    primary: ['Explore Project', '探索项目'],
    source: chapter01,
    lab: ROOT_LAB,
    tags: ['Numerical analysis', '数值分析'],
  },
  {
    id: 'gradient',
    chapter: '02 · 2.1',
    title: ['Gradient Descent', '梯度下降'],
    summary: [
      'An interactive exploration of convergence, oscillation, and dynamical stability. Follow two trajectories that share the same loss.',
      '从交互图形理解收敛、振荡和动力系统稳定性，观察两条拥有相同损失的迭代轨迹。',
    ],
    route: ARTICLE_ROUTE,
    primary: ['Read Exploration', '阅读交互文章'],
    source: `${REPO}/tree/main/chapters/02-optimization/2.1-gradient-descent`,
    labRoute: `${ARTICLE_ROUTE}#laboratory`,
    tags: ['Numerical optimization', '数值优化'],
  },
];
