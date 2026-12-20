#!/usr/bin/env python3
"""AIHR 文章學習與員工體驗決策平台 — 輕量靜態發布版打包工具。

設計原則：
1. 單一前端來源：直接複製根目錄 EX_Interactive_Lifecycle_Blueprint.html 為 index.html，不做任何 JS 字串修補。
2. 靜態按需載入：輸出輕量 data/articles-index.json 與單篇 data/articles/<slug>.json，首頁體積減少 >95%。
3. 整合實戰手冊：自動同步 EX 實戰手冊、Qualtrics 學習指南、問題思維框架與文章分類原則至 data/guides/。
4. 零重複肥大檔：清理發布版內冗餘的重複 HTML、SQLite binary 與重複 Markdown 副本。
"""

from __future__ import annotations

import json
import math
import re
import shutil
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_HTML = BASE_DIR / "EX_Interactive_Lifecycle_Blueprint.html"
SOURCE_DB = BASE_DIR / "AIHR文章學習" / "aihr_articles.db"
SOURCE_TAXONOMY_DOC = BASE_DIR / "AIHR文章學習" / "AIHR文章分類原則.md"
SOURCE_CLASSIFICATIONS = BASE_DIR / "AIHR文章學習" / "article_classifications.json"
SOURCE_HERO_RAW = BASE_DIR / "圖片" / "Gemini_Generated_Image_7kwdo47kwdo47kwd.jpg"
ROOT_ASSETS_DIR = BASE_DIR / "assets"
ROOT_DATA_DIR = BASE_DIR / "data"

PUBLISH_DIR = BASE_DIR / "AIHR文章學習_發布版"
PUBLISH_HTML = PUBLISH_DIR / "index.html"
PUBLISH_ASSETS_DIR = PUBLISH_DIR / "assets"
PUBLISH_DATA_DIR = PUBLISH_DIR / "data"

TAG_GROUP_KEYS = {
    "topic": "topic_tags",
    "cross_domain": "cross_domain_tags",
    "lifecycle": "lifecycle_tags",
    "content_type": "content_types",
}

# 整合至「實戰手冊」頁籤的公開通用知識文件（不含個人求職或私密筆記）
GUIDE_SPECS: list[dict[str, str]] = [
    {
        "id": "ex-master-guide",
        "group": "EX 員工體驗與分析",
        "title": "員工體驗數據分析實戰手冊",
        "summary": "21 章完整顧問級實戰指南：決策卡、O/X/ONA/B 資料整合、生命週期做法、SuccessFactors × Qualtrics × GCP/Python 實作。",
        "path": "EX_Analytics_Master_Guide.md",
    },
    {
        "id": "qualtrics-00",
        "group": "Qualtrics 30 天實戰指南",
        "title": "00｜Qualtrics 怎麼學（30 天總覽）",
        "summary": "30 天學習排程、與 Python／網站／ERP 的分工邊界，以及最終六項交付物。",
        "path": "Qualtrics學習/00_學習建議.md",
    },
    {
        "id": "qualtrics-01",
        "group": "Qualtrics 30 天實戰指南",
        "title": "01｜平台操作步驟",
        "summary": "從建立專案、出題、Survey Flow、邏輯分支、發布、回收到匯出的畫面操作順序。",
        "path": "Qualtrics學習/01_平台操作步驟.md",
    },
    {
        "id": "qualtrics-02",
        "group": "Qualtrics 30 天實戰指南",
        "title": "02｜學習資源清單",
        "summary": "中文教學影片、官方 XM Basecamp 課程、文件與大學講義整理。",
        "path": "Qualtrics學習/02_學習資源.md",
    },
    {
        "id": "qualtrics-03",
        "group": "Qualtrics 30 天實戰指南",
        "title": "03｜問卷設計與員工體驗",
        "summary": "題項寫法、員工聆聽節奏、匿名保護說法，以及高科技工廠與輪班情境要特別處理的細節。",
        "path": "Qualtrics學習/03_問卷設計與員工體驗.md",
    },
    {
        "id": "qualtrics-04",
        "group": "Qualtrics 30 天實戰指南",
        "title": "04｜Python 與網站整合",
        "summary": "Qualtrics API 三步驟拉資料、Webhook 推送與自建前端網站的分層安全架構。",
        "path": "Qualtrics學習/04_Python與網站整合.md",
    },
    {
        "id": "qualtrics-05",
        "group": "Qualtrics 30 天實戰指南",
        "title": "05｜企業資料與 IT 協作",
        "summary": "名冊快照、ERP 單向交換、小單位反推防護，以及跟 IT 開會必帶的一頁欄位契約。",
        "path": "Qualtrics學習/05_企業資料與IT協作.md",
    },
    {
        "id": "qualtrics-06",
        "group": "Qualtrics 30 天實戰指南",
        "title": "06｜給資料背景的人資分析師",
        "summary": "資料詞彙轉譯成人資管理語言、回應名單要求的話術與月會報告寫法。",
        "path": "Qualtrics學習/06_給資料背景的人資分析師.md",
    },
    {
        "id": "framework-business",
        "group": "問題思維與商業分析框架",
        "title": "問題思維與商業分析框架實戰指南",
        "summary": "經典商業分析架構全景對齊、實務應用案例與 Python 視覺化原型（KPI 樹、優先矩陣、漏斗、策略畫布）。",
        "path": "問題思維框架/問題思維與商業分析框架實戰指南.md",
    },
    {
        "id": "framework-thinking",
        "group": "問題思維與商業分析框架",
        "title": "《把問題化繁為簡的思考架構圖鑑》深度指南",
        "summary": "五大思考維度 × 60 款思維工具全景、六大核心思維引擎、跨國企業案例與 Python 量化原型。",
        "path": "問題思維框架/把問題化繁為簡的思考架構圖鑑_深度研究與實踐指南.md",
    },
    {
        "id": "aihr-taxonomy",
        "group": "知識庫分類與治理",
        "title": "AIHR 文章分類原則",
        "summary": "五大人資主分類、20 個受控主題次分類、11 個跨領域標籤與員工歷程命名治理規範。",
        "path": "AIHR文章學習/AIHR文章分類原則.md",
    },
]

QUALTRICS_FILE_TO_GUIDE_ID = {
    "00_學習建議.md": "qualtrics-00",
    "01_平台操作步驟.md": "qualtrics-01",
    "02_學習資源.md": "qualtrics-02",
    "03_問卷設計與員工體驗.md": "qualtrics-03",
    "04_Python與網站整合.md": "qualtrics-04",
    "05_企業資料與IT協作.md": "qualtrics-05",
    "06_給資料背景的人資分析師.md": "qualtrics-06",
}


def ensure_hero_assets() -> None:
    """產出並同步壓縮版 Hero 圖片（WebP + Progressive JPEG），大幅縮減載入體積。"""
    ROOT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    PUBLISH_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    jpg_out = ROOT_ASSETS_DIR / "hero-lifecycle.jpg"
    webp_out = ROOT_ASSETS_DIR / "hero-lifecycle.webp"

    if SOURCE_HERO_RAW.exists() and (not jpg_out.exists() or not webp_out.exists()):
        try:
            from PIL import Image

            im = Image.open(SOURCE_HERO_RAW).convert("RGB")
            im.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
            im.save(jpg_out, "JPEG", quality=80, optimize=True, progressive=True)
            im.save(webp_out, "WEBP", quality=80, method=6)
        except ImportError:
            shutil.copy2(SOURCE_HERO_RAW, jpg_out)

    for fname in ("hero-lifecycle.jpg", "hero-lifecycle.webp"):
        src = ROOT_ASSETS_DIR / fname
        if src.exists():
            shutil.copy2(src, PUBLISH_ASSETS_DIR / fname)


def load_tags(conn: sqlite3.Connection, slugs: list[str]) -> dict[str, dict[str, list[str]]]:
    result = {slug: {key: [] for key in TAG_GROUP_KEYS.values()} for slug in slugs}
    if not slugs:
        return result
    placeholders = ",".join("?" for _ in slugs)
    rows = conn.execute(
        f"""
        SELECT slug, tag_group, tag
        FROM article_tags
        WHERE slug IN ({placeholders})
        ORDER BY slug, tag_group, sort_order
        """,
        slugs,
    ).fetchall()
    for row in rows:
        key = TAG_GROUP_KEYS.get(row["tag_group"])
        if key:
            result[row["slug"]][key].append(row["tag"])
    return result


def collect_database_data() -> tuple[list[dict], dict[str, dict]]:
    """從 aihr_articles.db 讀取輕量文章列表與單篇全文詳情。"""
    if not SOURCE_DB.exists():
        raise FileNotFoundError(f"找不到母資料庫: {SOURCE_DB}，請先執行 AIHR文章學習/build_aihr_db.py")

    conn = sqlite3.connect(SOURCE_DB)
    conn.row_factory = sqlite3.Row
    try:
        list_rows = conn.execute(
            """
            SELECT slug, source_url, title_en, title_zh, author, published, modified, category,
                   substr(summary_en, 1, 280) AS summary_en,
                   substr(summary_zh, 1, 280) AS summary_zh,
                   has_en, has_zh, classification_version, needs_review,
                   (SELECT COUNT(*) FROM article_images i WHERE i.slug = articles.slug) AS image_count
            FROM articles
            ORDER BY modified DESC, published DESC, slug
            """
        ).fetchall()
        tags_by_slug = load_tags(conn, [row["slug"] for row in list_rows])

        article_list: list[dict] = []
        for row in list_rows:
            published = (row["published"] or "")[:10]
            modified = (row["modified"] or "")[:10] or published
            article_list.append(
                {
                    "slug": row["slug"],
                    "title": row["title_en"] or row["title_zh"] or row["slug"],
                    "title_zh": row["title_zh"] or "",
                    "url": row["source_url"],
                    "date": published,
                    "updated": modified,
                    "author": row["author"] or "",
                    "category": row["category"] or "人資營運與治理",
                    "primary_category": row["category"] or "人資營運與治理",
                    "summary_en": row["summary_en"] or "",
                    "summary_zh": row["summary_zh"] or "",
                    "has_en": bool(row["has_en"]),
                    "has_zh": bool(row["has_zh"]),
                    "image_count": row["image_count"],
                    "classification_version": row["classification_version"],
                    "needs_review": bool(row["needs_review"]),
                    **tags_by_slug[row["slug"]],
                }
            )

        full_rows = conn.execute("SELECT * FROM articles").fetchall()
        article_details: dict[str, dict] = {}
        for r in full_rows:
            slug = r["slug"]
            img_rows = conn.execute(
                "SELECT lang, src, alt FROM article_images WHERE slug = ? ORDER BY id",
                (slug,),
            ).fetchall()
            published = (r["published"] or "")[:10]
            modified = (r["modified"] or "")[:10] or published
            article_details[slug] = {
                "slug": slug,
                "title": r["title_en"] or r["title_zh"] or slug,
                "title_zh": r["title_zh"] or "",
                "url": r["source_url"],
                "date": published,
                "updated": modified,
                "author": r["author"] or "",
                "category": r["category"] or "人資營運與治理",
                "primary_category": r["category"] or "人資營運與治理",
                "summary_en": r["summary_en"] or "",
                "summary_zh": r["summary_zh"] or "",
                "body_en": r["body_en"] or "",
                "body_zh": r["body_zh"] or "",
                "has_en": bool(r["has_en"]),
                "has_zh": bool(r["has_zh"]),
                "classification_version": r["classification_version"],
                "needs_review": bool(r["needs_review"]),
                **tags_by_slug[slug],
                "images": [{"lang": im["lang"], "src": im["src"], "alt": im["alt"] or ""} for im in img_rows],
            }
    finally:
        conn.close()
    return article_list, article_details


def rewrite_guide_links(markdown_text: str) -> str:
    """把 Qualtrics 等手冊間的相對 .md 連結轉為站內切換連結 #guide:<id>。"""
    def repl(match: re.Match[str]) -> str:
        label, target = match.group(1), match.group(2)
        base = target.split("#", 1)[0].strip()
        if base in QUALTRICS_FILE_TO_GUIDE_ID:
            return f"[{label}](#guide:{QUALTRICS_FILE_TO_GUIDE_ID[base]})"
        if base.endswith("EX_Interactive_Lifecycle_Blueprint.html"):
            return f"[{label}](#lifecycle)"
        return match.group(0)

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl, markdown_text)


def collect_guides() -> tuple[list[dict], dict[str, dict]]:
    guides_index: list[dict] = []
    guides_detail: dict[str, dict] = {}
    for spec in GUIDE_SPECS:
        src_path = BASE_DIR / spec["path"]
        if not src_path.exists():
            print(f"   提醒：找不到手冊來源 {spec['path']}，已略過")
            continue
        raw = src_path.read_text(encoding="utf-8").lstrip("\ufeff")
        body = rewrite_guide_links(raw)
        # 移除開頭與 header 重複的 H1
        body_no_h1 = re.sub(r"^\s*#\s+[^\n]+\n+", "", body, count=1)
        chars = len(re.sub(r"\s+", "", body_no_h1))
        read_minutes = max(2, math.ceil(chars / 450))
        meta = {
            "id": spec["id"],
            "group": spec["group"],
            "title": spec["title"],
            "summary": spec["summary"],
            "source_file": spec["path"],
            "chars": chars,
            "read_minutes": read_minutes,
        }
        guides_index.append(meta)
        guides_detail[spec["id"]] = {**meta, "body": body_no_h1}
    return guides_index, guides_detail


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def sync_json_dir(target_dir: Path, items: dict[str, dict]) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    expected = {f"{key}.json" for key in items}
    for old in target_dir.glob("*.json"):
        if old.name not in expected:
            old.unlink()
    for key, payload in items.items():
        write_json(target_dir / f"{key}.json", payload)


def cleanup_legacy_publish_files() -> None:
    """移除過去單檔肥大架構遺留的重複檔案，讓 GitHub Pages 倉庫維持精簡。"""
    legacy_files = [
        PUBLISH_DIR / "AIHR文章學習與EX生命週期_發布版.html",
        PUBLISH_DIR / "aihr_articles.db",
    ]
    for path in legacy_files:
        if path.exists():
            path.unlink()
            print(f"   已清理舊重複檔案: {path.name}")
    for dirname in ("articles", "articles_zh"):
        d = PUBLISH_DIR / dirname
        if d.exists() and d.is_dir():
            shutil.rmtree(d)
            print(f"   已清理舊重複目錄: {dirname}/（原始檔保留於母專案 AIHR文章學習/）")


def write_publish_runtime_files(article_count: int, zh_count: int, guide_count: int) -> None:
    # 1. 極簡靜態本機伺服器（與 GitHub Pages 100% 相同讀取邏輯）
    publish_server_code = '''#!/usr/bin/env python3
"""AIHR 文章學習發布版：極簡本機靜態伺服器（與 GitHub Pages 完全一致）。"""

from __future__ import annotations

import argparse
import functools
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8768


class QuietStaticHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt: str, *args: object) -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-open", action="store_true", help="不自動開啟瀏覽器")
    args = parser.parse_args()

    handler = functools.partial(QuietStaticHandler, directory=str(ROOT))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    url = f"http://{args.host}:{args.port}/"
    print(f"發布版靜態預覽已啟動：{url}（按 Ctrl+C 停止）")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\n已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
'''
    (PUBLISH_DIR / "serve_blueprint.py").write_text(publish_server_code, encoding="utf-8")

    # 2. 雙擊啟動腳本
    publish_command = """#!/bin/zsh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

lsof -ti :8768 | xargs kill -9 2>/dev/null || true

echo "=========================================="
echo " 正在啟動「AIHR文章學習_發布版」靜態預覽..."
echo " 網址: http://127.0.0.1:8768"
echo "=========================================="

exec python3 "$DIR/serve_blueprint.py"
"""
    cmd_file = PUBLISH_DIR / "啟動發布版藍圖.command"
    cmd_file.write_text(publish_command, encoding="utf-8")
    cmd_file.chmod(0o755)

    # 3. 發布版 README
    readme_content = f"""# 人力資源學習與員工體驗決策平台（GitHub Pages 靜態發布版）

本目錄是專為 **GitHub Pages**（`https://artgistim.github.io/aihr-learn/`）設計的輕量純靜態網站套件，由母專案的 `build_site.py`／`export_publish.py` 自動同步產出。

## 收錄內容

- **AIHR 文章資料庫**：**{article_count} 篇**（**{zh_count} 篇**完整五段式繁體中文深度筆記），採五大主分類、20 個主題次分類與 11 個跨領域標籤。
- **員工生命週期決策藍圖**：9 階段 × 7 軌道互動矩陣，串聯站內相關 AIHR 文章，支援 2×／3× 高清 PNG 與 A3 橫式列印。
- **實戰手冊知識庫**：整合 **{guide_count} 份**實戰手冊（EX 數據分析實戰手冊、Qualtrics 30 天實戰指南、問題思維與商業分析框架、分類治理原則）。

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
"""
    (PUBLISH_DIR / "README.md").write_text(readme_content, encoding="utf-8")


def export() -> None:
    print("==================================================")
    print("開始建置輕量靜態發布版「AIHR文章學習_發布版」...")
    print("==================================================")

    PUBLISH_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_legacy_publish_files()

    print("1. 同步壓縮版 Hero 圖片...")
    ensure_hero_assets()

    print("2. 從 SQLite 輸出輕量文章索引與按需全文 JSON...")
    article_list, article_details = collect_database_data()
    zh_count = sum(1 for a in article_list if a["has_zh"])
    write_json(PUBLISH_DATA_DIR / "articles-index.json", article_list)
    sync_json_dir(PUBLISH_DATA_DIR / "articles", article_details)
    print(f"   文章數：{len(article_list)} 篇（有中文：{zh_count} 篇）")

    print("3. 同步實戰手冊知識庫（EX 手冊 / Qualtrics / 思維框架 / 分類原則）...")
    guides_index, guides_detail = collect_guides()
    for target_data_dir in (PUBLISH_DATA_DIR, ROOT_DATA_DIR):
        write_json(target_data_dir / "guides-index.json", guides_index)
        sync_json_dir(target_data_dir / "guides", guides_detail)
    print(f"   手冊數：{len(guides_index)} 份")

    print("4. 複製單一來源 index.html（零 patch）...")
    if not SOURCE_HTML.exists():
        raise FileNotFoundError(f"找不到母版 HTML：{SOURCE_HTML}")
    shutil.copy2(SOURCE_HTML, PUBLISH_HTML)
    shutil.copy2(SOURCE_TAXONOMY_DOC, PUBLISH_DIR / SOURCE_TAXONOMY_DOC.name)
    if SOURCE_CLASSIFICATIONS.exists():
        shutil.copy2(SOURCE_CLASSIFICATIONS, PUBLISH_DIR / SOURCE_CLASSIFICATIONS.name)

    print("5. 產生精簡發布版執行工具與說明文件...")
    write_publish_runtime_files(len(article_list), zh_count, len(guides_index))

    html_kb = PUBLISH_HTML.stat().st_size / 1024
    idx_kb = (PUBLISH_DATA_DIR / "articles-index.json").stat().st_size / 1024
    print("==================================================")
    print(f"打包完成！index.html={html_kb:.1f} KB, articles-index.json={idx_kb:.1f} KB")
    print(f"路徑：{PUBLISH_DIR}")
    print("==================================================")


if __name__ == "__main__":
    export()
