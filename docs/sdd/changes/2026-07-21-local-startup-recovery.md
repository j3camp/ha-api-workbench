# 變更規格：本機安裝與啟動腳本修復

## 狀態

- Owner: Codex
- State: complete
- Related requirements: FR-040, FR-041, FR-042, NFR-006, NFR-008
- Last updated: 2026-07-21

## 問題與預期成果

既有的 `start-local.sh` 與 `start-local.bat` 只以平台特定的 Python 檔案是否存在，判斷
`.venv` 是否可用。若虛擬環境曾由已移除的 Python 建立、Python 版本低於 3.9，或缺少
`pip`，腳本會在後續安裝階段以不明確的錯誤中止。Python 3.9 可能隨附不支援 PEP 660
editable install 的舊版 pip，也會讓目前的 `pyproject.toml` 安裝失敗。

此外，Git Bash 執行 Windows Python 時，`venv` 會建立 `.venv/Scripts/python.exe`，而不是
POSIX 版面的 `.venv/bin/python`。Shell 腳本若只檢查後者，會在成功建立環境後誤報
Python 無法使用。

修正後，兩套腳本會驗證虛擬環境的 Python 版本與可執行狀態，必要時以可用的 Python
3.9 以上版本重建，並在安裝相依套件前補建或更新 `pip`。本次不改變正式環境部署方式、
應用程式介面或設定格式。

## 驗收情境

1. **Given** `.venv` 不存在，**when** 使用者執行本機腳本，**then** 腳本以 Python 3.9
   以上版本建立環境、安裝缺少的 runtime dependencies，並建立缺少的 `.env`。
2. **Given** `.venv` 的 Python 無法執行或版本低於 3.9，**when** 使用者執行本機腳本，
   **then** 腳本清除並重建該可拋棄的虛擬環境，而不是在 `pip install` 階段失敗。
3. **Given** 虛擬環境缺少 `pip` 或其版本不支援 PEP 660，**when** 需要安裝或重新安裝，
   **then** 腳本先補建並升級至 `pip>=21.3` 再繼續。
4. **Given** 使用者傳入 help 或未知參數，**when** 腳本解析參數，**then** help 不會觸發
   環境異動，未知參數會以非零狀態結束。
5. **Given** 使用者在 Git Bash 執行 Windows Python，**when** `venv` 建立 `Scripts/python.exe`，
   **then** Shell 腳本會選用該直譯器並繼續安裝或啟動。

## 需求影響

- 保留的既有需求：FR-040、FR-041、FR-042、NFR-006、NFR-008
- 變更的既有需求：無；本次修復使實作符合既有合約。
- 新增需求：無。

## 設計

- Owning components: `start-local.sh`、`start-local.bat`、啟動腳本測試。
- Interface or data-flow changes: 命令列介面不變；安裝前新增虛擬環境健康檢查與修復
  流程。Shell 腳本會依序探測 `.venv/bin/python` 與 `.venv/Scripts/python.exe`，以支援
  原生 POSIX shell 與 Git Bash。
- Security and privacy impact: 不處理或輸出 Home Assistant token；`.env` 行為不變。
- Compatibility and migration: 支援 Python 3.9 以上；既有可用 `.venv` 不會重建，失效環境
  會以 `venv --clear` 重建。
- Alternatives considered: 要求使用者手動刪除 `.venv`，但錯誤不易診斷且無法滿足可靠的
  no-Docker setup 流程，因此未採用。

## 工作項目

- [x] 確認需求與設計基線不需改寫。
- [x] 實作最小完整修正。
- [x] 新增參數處理回歸測試。
- [x] 執行 shell 與 batch 語法／行為檢查。
- [x] 執行 `ruff check .`。
- [x] 執行 `pytest --cov=ha_workbench`。
- [x] 執行啟動與 `GET /healthz` smoke check。

## 驗證證據

- 情境 1、2：`tests/test_start_local_scripts.py` 以隔離目錄驗證 `--setup-only` 會重建
  失效的 Windows `.venv`、建立 `.env`，且新 Python 版本為 3.9 以上；相同測試會在
  Linux CI 驗證 shell 路徑。
- 情境 5：Windows Git Bash 隔離測試從沒有 `.venv` 的狀態執行
  `start-local.sh --setup-only`，確認建立並選用 `.venv/Scripts/python.exe`，最後回報
  環境可用。
- 情境 3：以 Python 3.9 隨附的 pip 20.2.3 重現 editable install 失敗，腳本現會先補建
  pip 並升級至 `pip>=21.3`。
- 情境 4：Windows batch 的 `-h`、`--help`、未知參數測試通過；Git Bash 的
  `bash -n`、help 與未知參數檢查通過（未知參數 exit 2）。
- 安全檢查：測試確認缺少 `pyvenv.cfg` 的 `.venv` 目錄不會被清除；shell 另拒絕
  symbolic link。
- `ruff check .`：通過。
- `pytest --cov=ha_workbench --cov-report=term-missing`：50 passed、3 skipped，總 coverage
  64%；跳過項目為目前 Windows 主機無法直接執行的 Bash 參數測試。
- 啟動 smoke check：以 `127.0.0.1:18080` 啟動 `wsgi.py`，`GET /healthz` 回傳
  `{"service":"ha-api-workbench","status":"ok"}`。
- `git diff --check`：通過。

殘餘風險：本機僅能完整執行 Windows 重建流程；Linux 的對應隔離測試將由既有
Ubuntu CI matrix 執行。未修改或清除工作目錄中原有的 `.venv`。
