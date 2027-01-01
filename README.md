# 33 Works Safe Duplicate File Cleaner

> 找出檔名不同、位置不同，但內容完全相同的檔案。先確認，再安全整理。  
> Find files with different names or locations but identical contents. Review first, then clean up safely.

[Latest release: v1.3.1](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/releases/tag/v1.3.1) · [支持 33 Works 持續開發｜Support development](https://payment.ecpay.com.tw/QuickCollect/PayData?UV8kunudvpag0i8o5BpVheak%2blji826yhTg%2f3%2bI2iDo%3d)

> **[下載 v2.0.0-dev.3 免費預覽 ZIP](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/raw/refs/heads/main/downloads/33Works-Safe-Duplicate-Cleaner-v2.0.0-dev.3-preview.zip)** · 穩定版仍為 v1.3.1。Windows 11 需 Python 3.11 含 Tk。解壓至新資料夾，開啟 `v2/start-demo.cmd`。真實資料夾僅供掃描，暫存與還原限合成測試資料，無法釋放空間。請勿將私人檔案放入 `v2/test-artifacts`。
>
> SHA-256 `e6c41bb668efc61aa6e80ffca1165cf5234b3193574ed5ceb41e0db7204d374f`
> **[Download v2.0.0-dev.3 free preview ZIP](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/raw/refs/heads/main/downloads/33Works-Safe-Duplicate-Cleaner-v2.0.0-dev.3-preview.zip)** · Stable remains v1.3.1. Windows 11 with Python 3.11 and Tk. Extract to a fresh folder and run `v2/start-demo.cmd`. Real folders are scan-only. Quarantine and restore are limited to synthetic fixtures and free no space. Keep personal files out of `v2/test-artifacts`.
>
> SHA-256 `e6c41bb668efc61aa6e80ffca1165cf5234b3193574ed5ceb41e0db7204d374f`

## V2.0.0-dev.3 免費預覽｜Free preview

- [Preview release and exact ZIP](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/releases/tag/v2.0.0-dev.3-preview)；[來源程式｜Preview source](v2/)。
- Windows 11 + Python 3.11（Tk）。預覽 ZIP 397,469 bytes，SHA-256: `e6c41bb668efc61aa6e80ffca1165cf5234b3193574ed5ceb41e0db7204d374f`。
- 真實資料夾只可唯讀掃描；暫存／還原只限工具產生的合成資料。不是完整 V2，也不會釋放真實磁碟空間。不要把私人檔案放進測試資料夾。下方資源回收筒、Windows 10/11 與無需 Python 的描述僅屬 v1.3.1 穩定版。
- Real folders are scan-only. Quarantine and restore work only on synthetic test fixtures. This is not a full V2 release and cannot reclaim real disk space. Do not put private files into test fixtures. The Recycle Bin, Windows 10/11 and no-Python descriptions below apply to v1.3.1 only.

![33 Works](app/assets/33works-logo.png)

這是一套給 Windows 使用者的重複檔案整理工具。它不只比較檔名，而是先依副檔名與檔案大小篩選，再使用 SHA-256 核對檔案內容。

只有內容完全相同的檔案才會列入同一組；工具不會自動替使用者刪除檔案。

## Why this tool｜為什麼製作它

工作資料經常被複製到不同資料夾，甚至改成不同檔名。只看名稱很難判斷是否能刪除，而直接交給清理軟體自動處理又容易不安心。

本工具的設計重點是：

- Exact-content matching with SHA-256｜使用 SHA-256 核對實際內容
- Human review before cleanup｜每一組都由使用者親自確認
- Recycle Bin instead of permanent deletion｜只移到 Windows 資源回收筒
- Clear paths, sizes and dates｜清楚顯示位置、大小與修改時間
- Local processing｜檔案全程在本機處理
- Verified on Windows 11｜已通過 Windows 11 實機啟動、掃描與操作測試

## Features｜功能

- 找出檔名不同但內容完全相同的檔案
- 將三份以上的相同內容合併為同一組
- 顯示完整路徑、大小、時間及 SHA-256
- 圖片縮圖與常見檔案類型預覽
- 可直接開啟檔案或顯示所在資料夾
- 自行選擇要保留的版本
- 不確定時可選擇全部保留／忽略
- 產生 HTML、CSV 與處理紀錄
- 移除項目進入 Windows 資源回收筒

## Download｜下載

[⬇️ Download Windows v1.3.1｜下載 Windows v1.3.1](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/raw/refs/heads/main/downloads/Safe-Duplicate-File-Cleaner-Windows-v1.3.1.zip)

[View release notes｜查看正式發行說明](https://github.com/dw5000tw-33/safe-duplicate-file-cleaner/releases/tag/v1.3.1)

下載 ZIP 後請完整解壓縮，再雙擊 `start.cmd`。檔案的 SHA-256 可在 [SHA256SUMS.txt](SHA256SUMS.txt) 核對。

### System requirements｜系統需求

- Windows 10 or Windows 11
- Windows PowerShell 5.1 or later
- 不需要安裝 Python

## How it works｜判定方式

1. 依副檔名與檔案大小找出候選檔案。
2. 對候選檔案計算 SHA-256。
3. 只有大小與 SHA-256 都相同的檔案才會歸入同一組。
4. 使用者親自選擇保留版本。
5. 執行前再次核對內容並顯示確認視窗。
6. 其他版本移到 Windows 資源回收筒。

## Privacy and network behavior｜隱私與網路行為

- 掃描、雜湊計算、預覽及報告都在本機執行。
- 工具不會上傳檔案、檔名、路徑或掃描結果。
- 工具不包含使用情況追蹤或分析服務。
- 只有使用者主動點擊「加入官方 LINE」或「支持 33 Works」時，才會用預設瀏覽器開啟相對應網站。

## Important limitations｜重要限制

- 本工具尋找的是「內容完全相同」的檔案，不是肉眼看起來相似的照片。
- 照片若經過裁切、縮圖、重新壓縮或修改中繼資料，就不會被視為完全相同。
- 大量檔案或大型影片需要較長的掃描時間。
- 第一次使用建議先選擇有備份的小型測試資料夾。

## Security｜安全

原始碼公開於 `app/checker.ps1`。安全問題請參閱 [SECURITY.md](SECURITY.md)。

Windows 可能對從網路下載的批次檔或 PowerShell 指令碼顯示提醒。請只使用本 Repository README 提供的官方下載連結，並在執行前確認來源與 SHA-256。

## Version history｜版本紀錄

請參閱 [CHANGELOG.md](CHANGELOG.md)。

## License｜授權

本專案採用 [MIT License](LICENSE)。

## Feedback｜回饋

如果你遇到問題，請透過 GitHub Issues 提供：

- Windows 版本
- 操作步驟
- 錯誤畫面或 `掃描錯誤.txt`
- 測試資料的檔案數量與類型（請勿上傳私人檔案）

如果這個工具對你有幫助，歡迎按下 **Star**，方便取得後續更新。

## Support 33 Works｜支持開發

這個工具免費提供，所有功能都不需要付款。如果它確實幫你節省了整理檔案的時間，歡迎透過綠界自願支持後續維護、錯誤修正與新工具開發。

[透過綠界支持 33 Works](https://payment.ecpay.com.tw/QuickCollect/PayData?UV8kunudvpag0i8o5BpVheak%2blji826yhTg%2f3%2bI2iDo%3d)

支持完全自願，不影響工具下載、使用或任何功能。

---

Built by [33 Works](https://github.com/dw5000tw-33)
