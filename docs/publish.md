# Publishing checklist

Recommended repository: `AnjaliChaurasiya11/railway-safety-analytics`.

1. Extract the GitHub-ready archive (not the private-results archive). Create a new repository, initially private if unsure about project-sharing permission.
2. Decide on a license for the new code and confirm the original team credit and any institutional restrictions. The historical dataset is not redistributed.
3. Verify the extraction contains the demo only, and run the tests in the README.
4. Push the extracted repository from an authenticated terminal, after creating an empty repository on GitHub:

```bash
git init
git add .
git commit -m "Build reproducible railway safety analytics portfolio"
git branch -M main
git remote add origin https://github.com/AnjaliChaurasiya11/railway-safety-analytics.git
git push -u origin main
```

5. Open the Actions tab and wait for the quality-gate workflow, including PostgreSQL. Open the PBIP in Power BI Desktop and verify/refresh. Add a screenshot only from the fictional demo unless written permission for the actual data exists. Make public only when permissions are confirmed; do not upload the private pack.
