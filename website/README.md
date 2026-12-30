# Public leaderboard

Build the reviewed site from a checkout of `main` using Python 3.10+ and the standard
library. No network, package installation, model runs, credentials or separate release
download are required. Run the commands from the repository root.

```sh
python3 website/build.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

Open [the local leaderboard](http://127.0.0.1:8000/) or open `dist/site/index.html`
directly. The site includes the English and Chinese versions of the v1.0.0 leaderboard,
the six analysis views, the blog and all fonts and figures. Only `index.html` and
`.nojekyll` belong in the deployment directory.

## Edit and preview

- [The HTML template](src/index.html) embeds the styles, article and release data.
  The JavaScript modules in `src/v1.0.0/` share a lexical scope
  and are concatenated in the order given by `MODULES` in [build.py](build.py).
  The build replaces named placeholders such as `__RISK__` with JSON.
- `data/v1.0.0/leaderboard.json` contains the reviewed external standings.
  The Public guide, diagnostics, risk curves and timing summaries live beside it.
- Keep the [English](blog/en.html) and [Chinese](blog/zh.html) articles in sync.
  The [article renderer](src/v1.0.0/article.js) draws seven interactive figures.
  Update both languages when figures change.
  Review the offline comparison, the binary screenshot timing panel and the price currency.
- [The asset manifest](assets.json) pins the fonts and blog figures. The distribution
  [check](../tools/check_distribution.py) pins the two README SVGs separately.
  Keep the font notices and original image credits. Preserve
  whitespace in the source fragments to reproduce the exact reviewed HTML.

```sh
python3 website/build.py --preview --out dist/preview
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist/preview
```

Preview skips only the final page digest. Never deploy the preview. Review the site
on desktop and mobile in English and Chinese.
Check the default Private view, Public switch, downloads, scenarios, analysis,
submission guide and blog.

## Review and release

1. Use only approved public aggregates. Keep private inputs, individual predictions,
   held-out benchmark identities, exact held-out counts, detailed billing denominators
   and non-public models outside this repository. Check the source, rendered figures,
   downloads and page together. A hidden control does not protect embedded data.
2. After reviewing any new media, update its digest in [assets.json](assets.json).
   Review the manifest diff before updating `ASSET_DIGEST` in
   [the distribution check](../tools/check_distribution.py). Review any change to
   the HTML digest independently before updating [the approved versions](../tools/pages.py).
3. Run the checks and rebuild from the approved commit. The ZIP is optional.

```sh
python3 tools/check_distribution.py --source .
python3 website/build.py --release v1.0.0 --out dist/site --archive dist/pages.zip
```

The [Pages workflow](../.github/workflows/pages.yml) runs only on explicit dispatch
from the official repository's main branch with the approved version and confirmation.
It builds locally and verifies the HTML digest before staging the two deployment files.
A push alone does not publish anything. See [release controls](../docs/maintainers/release.md).
