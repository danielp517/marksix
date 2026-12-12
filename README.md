# 香港六合彩 2000 期走勢圖及智能預測分析系統 (GitHub Pages 版)

一個專為香港六合彩（Mark Six）歷史走勢分析、間隔週期統計、重複現概率預測及對獎回測設計的互動式網頁應用。支援直接上傳至 GitHub 並透過 **GitHub Pages** 一鍵上線。

## 功能特色

1. **2000 期經典走勢矩陣（由舊至新排列）**
   - 左上角對角線分割表頭（「號碼」／「期數」），`1–49` 號橫向排列，正選 6 碼以紅色標記，特別號可切換顯示。
   - 支援遺漏值顯示、重號框線高亮與點擊號碼表頭整列高亮。
2. **每期開出間隔統計**
   - 統計 `1–49` 號的平均間隔期數、當前已隔期數、最大間隔期數、重複現概率與最近 5 次間隔序列。
3. **三組參考預測 + 三合一終極整合（1 組）**
   - 結合重複現概率與間隔週期生成「主推組」、「參考組 A」、「參考組 B」，並自動交叉重疊加權整合成 **1 組終極 6 碼 + 特別號參考**。
4. **上期對獎與近 10 期回測比較**
   - 自動比對最新一期與近 10 期每組參考號碼命中情形。
5. **開獎數據更新與匯入**
   - 內建 `data/draws.json`（含 2000 期數據及 `26/129` 基準），支援貼上開獎文字解析入庫、JSON 匯入/匯出與新增期數。

## 快速部署到 GitHub Pages

1. 在 GitHub 建立新 Repository（例如 `marksix-2000-tracker`）。
2. 將本專案完整檔案（`index.html`、`data/draws.json`、`.github/workflows/deploy.yml`、`README.md`）上傳至 `main` 分支。
3. 前往 GitHub 倉庫 **Settings → Pages**，將 **Source** 設為 **GitHub Actions**。
4. 等待 Workflow 完成後，即可透過 `https://<你的用戶名>.github.io/<倉庫名>/` 開啟使用。

## 自動同步馬會最新開獎

`.github/workflows/sync-data.yml` 每日 09:00 及 22:45（香港時間）執行 `scripts/sync_draws.py`，
從 HKJC 取得最新結果並更新 `data/draws.json`，之後自動重新部署。

- 首次請到 **Actions → Sync Mark Six data from HKJC → Run workflow**，剔選 `rebuild` 重建完整真實歷史。
- 需要 **Settings → Actions → General → Workflow permissions** 設為 *Read and write*。
