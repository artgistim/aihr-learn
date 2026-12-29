# 人力資源學習與員工體驗決策平台（GitHub Pages）

線上網址：`https://artgistim.github.io/aihr-learn/`

本儲存庫為純靜態網站發布產物（由母專案 `build_site.py` 自動生成，請勿直接手動編輯生成檔）。

## 收錄內容

- **AIHR 文章資料庫**：**156 篇**（**156 篇**完整五段式繁體中文深度筆記），涵蓋五大主分類、20 個主題次分類與 11 個跨領域標籤。
- **員工生命週期決策藍圖**：9 階段 × 7 軌道互動矩陣，串聯站內相關 AIHR 文章，支援 2×／3× 高清 PNG 與 A3 橫式列印。
- **實戰手冊知識庫**：整合 **15 份**完整實戰手冊（EX 數據分析實戰手冊、Qualtrics 30 天實戰指南、問題思維與商業分析框架、分類治理原則）。

## 靜態檔案結構

```text
index.html                     # 單一輕量前端（~135 KB）
assets/
  hero-lifecycle.webp          # 壓縮主視覺 WebP（~160 KB）
  hero-lifecycle.jpg           # 相容備援 JPEG（~200 KB）
data/
  articles-index.json          # 輕量文章索引（首頁一次載入）
  articles/<slug>.json         # 單篇文章全文（點擊時按需載入）
  guides-index.json            # 實戰手冊目錄
  guides/<id>.json             # 單份實戰手冊內容
```
