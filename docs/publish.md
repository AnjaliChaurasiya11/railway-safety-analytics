# Publishing and deployment

The public portfolio uses the authorized national aggregate files, with source fingerprints and attribution. Do not upload the enriched workbook or legacy mixed-grain CSV. The synthetic `demo/` remains a regression fixture.

For GitHub Pages, select Settings → Pages → Deploy from a branch → main → /docs → Save. The entry point is `docs/index.html`, a self-contained browser dashboard; no server, credentials, or external analytics service is needed.

GitHub Actions runs the data quality checks and browser smoke tests. On a successful push to main, its browser-preview job captures dashboard screenshots and commits those PNG files to `docs/screenshots/`. Review the automated checks and actual render; verify the native PBIP independently on Windows using the Power BI handoff.
