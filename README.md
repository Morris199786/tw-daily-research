# 台股每日研究日報

固定 2026-12-01 正式版型，研究由 GPT 完成，發布由 GitHub Actions 執行。

- `scripts/bootstrap.py`：下載並驗證歷史母版，SHA1 固定。
- `research/YYYY-MM-DD.json`：研究結果及按母版組裝的 HTML 章節。
- `scripts/render.py YYYY-MM-DD`：完整性檢查並生成日報。
- `public/reports/`：保存歷史版本。
- `public/index.html`：最新日報。

尚未驗收的資料不得發布。正式部署需配置 VERCEL_TOKEN、LINE_REPORT_TOKEN secrets；禁止將憑證寫入檔案。既有 Vercel project ID 與 team ID 使用 workflow 變數，不建立新專案。
