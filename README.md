# 人力資源學習與員工體驗決策平台（GitHub Pages 靜態發布版）

本目錄是專為 **GitHub Pages**（`https://artgistim.github.io/aihr-learn/`）設計的輕量純靜態網站套件，由母專案的 `build_site.py`／`export_publish.py` 自動同步產出。

## 收錄內容

- **AIHR 文章資料庫**：**151 篇**（**151 篇**完整五段式繁體中文深度筆記），採五大主分類、20 個主題次分類與 11 個跨領域標籤。
- **員工生命週期決策藍圖**：9 階段 × 7 軌道互動矩陣，串聯站內相關 AIHR 文章，支援 2×／3× 高清 PNG 與 A3 橫式列印。
- **實戰手冊知識庫**：整合 **11 份**實戰手冊（EX 數據分析實戰手冊、Qualtrics 30 天實戰指南、問題思維與商業分析框架、分類治理原則）。

## 靜態架構（輕量、按需載入、易維護）

```text
index.html                     # 單一輕量前端（~125 KB，與母專案一致）
assets/
  hero-lifecycle.webp          # 壓縮主視覺 WebP（~160 KB）
  hero-lifecycle.jpg           # 相容備援 JPEG（~200 KB）
data/
  articles-index.json          # 輕量文章索引（首頁一次載入）
  articles/<slug>.json         # 單篇文章全文（點擊時按需載入）
  guides-index.json            # 實戰手冊目錄
  guides/<id>.json             # 單份實戰手冊內容
```

## 本機預覽與部署

- **本機預覽**：雙擊 `啟動發布版藍圖.command` 或執行 `python3 serve_blueprint.py`（開啟 `http://127.0.0.1:8768`）。
- **更新打包**：在母專案執行 `python3 build_site.py`，或於本目錄執行 `python3 export_publish.py`。
- **推送上線**：確認變更後執行 `./push_to_github.command`（或手動 `git add` / `commit` / `push`）。
