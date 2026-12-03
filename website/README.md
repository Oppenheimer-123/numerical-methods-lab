# Numerical Methods Lab portfolio

Astro builds six static pages, organized as three pairs of English and Chinese routes. The home page reads project metadata from `src/data/projects.mjs`. The bilingual article uses MDX and locally bundled KaTeX. Its SVG demonstrations share the browser numerical module in `src/lib/gradient.mjs`. The static source and data links are copied from Chapter 02 during the build.

The existing Streamlit app remains the full lab. Its current public site serves Chapter 01. Section 2.1 can be opened from a local Streamlit session, and the article demonstrations can run without Streamlit.

## Local preview and build

Use Node.js 24 and pnpm 11. Commands start at the repository root.

~~~powershell
pnpm --dir website install --frozen-lockfile
pnpm --dir website dev --host 127.0.0.1
pnpm --dir website test
pnpm --dir website build
pnpm --dir website preview --host 127.0.0.1 --port 4322
~~~

The dev server uses `http://127.0.0.1:4321/numerical-methods-lab/`. The build goes to `website/dist`. Its preview uses the same repository path on port 4322.

Browser captures from the production preview are available for the [desktop home page](../docs/portfolio/screenshots/portfolio-home.png), [English article](../docs/portfolio/screenshots/portfolio-article.png), [symmetric steps demo](../docs/portfolio/screenshots/portfolio-symmetric.png), [Chinese mobile home page](../docs/portfolio/screenshots/portfolio-mobile-home.png), and [mobile replay](../docs/portfolio/screenshots/portfolio-mobile-demo.png).

To run both workspaces, leave the dev server on port 4321 and launch Streamlit on its default port 8501 in a second terminal.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r chapters/01-root-finding/1.4-qeb/requirements.txt -e ".[app]"
.\.venv\Scripts\python.exe -m streamlit run app/lab.py --server.address 127.0.0.1
~~~

The article's laboratory link opens `http://127.0.0.1:8501/?lab=gradient`. If a public Gradient Descent Lab becomes available, set `PUBLIC_GRADIENT_LAB_URL` when building the portfolio. A Streamlit lab can use `NUMERICAL_LAB_PORTFOLIO_URL` to link to a different portfolio base URL. Both settings are optional.

## Reproduce the experiments

~~~powershell
.\.venv\Scripts\python.exe chapters/02-optimization/2.1-gradient-descent/run_experiments.py
.\.venv\Scripts\python.exe website/scripts/generate-gradient-benchmarks.py
.\.venv\Scripts\python.exe website/scripts/generate-gradient-benchmarks.py --check
pnpm --dir website test
.\.venv\Scripts\python.exe -m pytest -q
~~~

The generator runs Python trajectories independently of the browser code. The Node tests compare both implementations against that fixture, including classification near representable boundaries and stopping after nonfinite arithmetic.

## Publish after review

1. Commit and push the reviewed work to the existing repository's `main` branch.
2. In **Settings → Pages → Build and deployment**, set **Source** to **GitHub Actions**.
3. In **Actions**, select **Publish the portfolio to GitHub Pages**, use **Run workflow**, and choose `main`. The workflow builds the static site and publishes `website/dist`.
4. Open the URL shown in the workflow result. The configured project path is `https://oppenheimer-123.github.io/numerical-methods-lab/`.

The workflow uses a manual trigger. [Astro GitHub Pages guide](https://docs.astro.build/en/guides/deploy/github/) · [Project chapters](../README.md)
