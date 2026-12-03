export const REPO = 'https://github.com/Oppenheimer-123/numerical-methods-lab';
export const ROOT_LAB = 'https://oppenheimer-numerical-lab.streamlit.app/';
export const ARTICLE_ROUTE = 'explorations/gradient-descent/';
export const ROOT_ROUTE = 'projects/root-finding/';

export function sitePath(lang, route = '') {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const locale = lang === 'zh' ? '/zh' : '';
  return `${base}${locale}/${route.replace(/^\//, '')}`;
}
