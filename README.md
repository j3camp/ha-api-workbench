# HA API Workbench

一個獨立於 Home Assistant、以 Python／Flask 打造的模組化 API 實驗與 GUI 開發工具。

它不需要 custom component 或 blueprint。瀏覽器只和 Workbench 溝通，Home Assistant access token 留在 Flask 服務的記憶體中；Workbench 再透過官方 REST API 與 WebSocket API 讀取狀態、監聽事件及執行 action。

> 專案目前為 `0.1.0-alpha`。Action Console 會操作真實設備，請先在測試 instance 或非關鍵 entity 上使用。

## 介面預覽

### 模組化 Dashboard

Dashboard 可自由組合 connection、entity、event 與 action widgets，並保存個人化 layout。

![HA API Workbench 模組化 Dashboard](docs/images/dashboard.png)

### API Catalog

API Catalog 集中呈現文件化的 REST／WebSocket 操作，並提供可直接執行與檢視 response 的
request runner。

![HA API Workbench API Catalog 與 request runner](docs/images/api-catalog.png)

## 功能

- Home Assistant instance 連線與版本狀態
- 官方 REST／WebSocket API catalog
- 通用 REST request builder 與 WebSocket command runner
- 即時 `state_changed` event stream
- Entity state explorer
- Action Console，寫入操作必須明確確認
- GridStack 模組化 dashboard，可拖曳、縮放、增刪與保存 layout
- Chart.js 即時 numeric entity 圖表
- Home Assistant Jinja Template Lab
- Sandboxed Widget Playground
- `postMessage` API bridge，客製 widget 無法直接讀取 access token
- Docker Compose、pytest、Ruff 與 GitHub Actions CI

## 系統架構

瀏覽器不直接連線 Home Assistant。Flask 依 signed session 的 opaque client ID 管理記憶體內
connection，並把即時訊息限制在同一個 Socket.IO room。Token 只存在 backend client object。

```mermaid
flowchart LR
    Browser["Browser<br/>Dashboard / Catalog / Playground"]

    subgraph Workbench["HA API Workbench · single process"]
        Pages["Flask pages + JSON API"]
        Socket["Private Socket.IO room"]
        Manager["ConnectionManager<br/>one connection per signed session"]
        Rest["HomeAssistantRestClient"]
        Ws["HomeAssistantWebSocketClient"]
        Sandbox["Sandboxed iframe<br/>allow-scripts"]
    end

    HA["Home Assistant"]

    Browser --> Pages
    Browser <--> Socket
    Browser --> Sandbox
    Sandbox -->|"allowlisted postMessage bridge"| Browser
    Pages --> Manager
    Socket <--> Manager
    Manager --> Rest
    Manager --> Ws
    Rest -->|"HTTP(S) /api only"| HA
    Ws <-->|"WS(S) /api/websocket"| HA
```

元件責任、trust boundary 與 deployment 限制以
[Technical design](docs/sdd/design.md) 和 [Architecture](docs/ARCHITECTURE.md) 為準。

## Guarded API 流程

所有 Home Assistant 操作先確認 signed session 是否有 connection。JSON endpoint 只接受 object；
REST 非 `GET` request，以及 `call_service`／`fire_event`，都必須帶 literal JSON boolean
`confirm: true`。UI 的確認提示只是額外保護，不能取代 server-side guard。

```mermaid
flowchart TD
    Start["Workbench API request"] --> Connected{"Session has HA connection?"}
    Connected -- "No" --> E409["409 · connect first"]
    Connected -- "Yes" --> Object{"JSON body is an object?"}
    Object -- "No" --> E400["400 · public error envelope"]
    Object -- "Yes" --> Write{"REST write or state-changing WS command?"}
    Write -- "Yes" --> Confirm{"confirm is literal true?"}
    Confirm -- "No" --> E400
    Confirm -- "Yes" --> Validate["Backend client validates command / method / /api path"]
    Write -- "No" --> Validate
    Validate --> Valid{"Caller input valid?"}
    Valid -- "No" --> E400
    Valid -- "Yes" --> Upstream["Call Home Assistant with bounded timeout"]
    Upstream --> Result{"Upstream succeeds?"}
    Result -- "No" --> E502["502 · public error envelope"]
    Result -- "Yes" --> E200["200 · bounded response wrapper"]
```

## WebSocket command 與事件循序

WebSocket client 使用 server-assigned monotonic ID 關聯 command result；`state_changed` 在連線後
自動訂閱，事件只傳給擁有該 connection 的 browser room。

```mermaid
sequenceDiagram
    participant Widget as Dashboard widget
    participant API as Flask API route
    participant Manager as ConnectionManager
    participant WS as HA WebSocket client
    participant HA as Home Assistant
    participant Room as Private Socket.IO room

    Widget->>API: POST /api/ha/ws
    API->>Manager: get(signed client ID)
    Manager-->>API: session-owned connection
    API->>API: validate JSON and confirmation policy
    API->>WS: command(payload)
    WS->>WS: assign monotonic ID and register waiter
    WS->>HA: command with server-assigned ID
    HA-->>WS: result with matching ID
    WS-->>API: correlated result
    API-->>Widget: stable JSON response

    HA-->>WS: subscribed event
    WS->>Manager: session event callback
    Manager->>Room: emit ha_event to owner only
    Room-->>Widget: ha:event DOM bridge
```

## 快速啟動

### Docker Compose

```bash
cp .env.example .env
# 修改 .env 的 FLASK_SECRET_KEY
docker compose up --build
```

開啟 <http://localhost:8080>。

### 本機 Python

需要 Python 3.9 以上：

Windows 可直接雙擊 `start-local.bat`，或在終端執行：

```bat
start-local.bat
```

Linux／macOS 使用：

```bash
chmod +x start-local.sh
./start-local.sh
```

腳本會在第一次執行時建立 `.venv`、安裝執行依賴，並由 `.env.example` 建立 `.env`。可使用 `--setup-only` 只準備環境，或使用 `--reinstall` 重新安裝依賴。

也可以手動執行：

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python wsgi.py
```

## 連接 Home Assistant

1. 在 Home Assistant 個人資料頁建立 Long-Lived Access Token。
2. 開啟 Dashboard 的 **HA Connection** widget。
3. 輸入 instance URL，例如 `http://homeassistant.local:8123`。
4. 貼上 token 並連線。

Workbench 不會把 token 寫入 localStorage、SQLite 或 repository。服務重啟後需要重新連線。

正式多使用者部署應改用 Home Assistant OAuth／IndieAuth；Long-Lived Access Token 適合本機開發與單人部署。

## 內建 API Catalog

REST 範例包括：

- `GET /api/`, `/api/config`, `/api/components`
- `GET /api/events`, `/api/services`
- `GET /api/states`, `/api/states/{entity_id}`
- `GET /api/history/period`, `/api/logbook`
- `POST /api/template`
- `POST /api/events/{event_type}`
- `POST /api/services/{domain}/{service}`
- `POST`／`DELETE /api/states/{entity_id}`

WebSocket 範例包括：

- `get_states`, `get_config`, `get_services`
- `subscribe_events`
- `call_service`, `fire_event`, `ping`

Catalog 只收錄 Home Assistant 公開文件中的核心介面。未文件化的 frontend registry 或 Energy Dashboard internal endpoint 不會成為必要依賴。

官方文件：

- [REST API](https://developers.home-assistant.io/docs/api/rest/)
- [WebSocket API](https://developers.home-assistant.io/docs/api/websocket/)
- [Authentication API](https://developers.home-assistant.io/docs/auth_api/)

## Widget 開發

Dashboard widget 是 ES module，需匯出：

```js
export async function mount(root, context) {
  root.innerHTML = '<button>Load states</button>';
  root.querySelector('button').onclick = async () => {
    const result = await context.api.states();
    console.log(result.states);
  };

  // Optional cleanup callback
  return () => console.log('widget removed');
}
```

將 module 放在 `src/ha_workbench/static/widgets/`，並在 `widgets.py` 註冊 manifest。完整介面請見 [Widget SDK](docs/WIDGET_SDK.md)。

Playground 適合快速原型，不需修改 repository。它提供：

```js
const states = await ha.rest('GET', '/api/states');
const result = await ha.ws({
  type: 'call_service',
  domain: 'light',
  service: 'turn_on',
  target: { entity_id: 'light.example' }
}, true);
```

第二個參數 `true` 是寫入確認。沒有明確確認時，Workbench 後端會拒絕 `call_service`、`fire_event` 及非 GET REST request。

## 安全模型

- Token 只存在 server-side connection object。
- API proxy 只允許同一 HA host 下的 `/api` path。
- 不接受 URL 內嵌 username/password。
- REST 寫入與具副作用的 WebSocket command 需要 `confirm=true`。
- Playground iframe 使用 `sandbox="allow-scripts"`，透過 message bridge 呼叫 API。
- Docker 使用非 root 使用者。
- 預設單一 Gunicorn worker，因 connection registry 存在記憶體。

若公開到區域網路以外，請再加上 TLS reverse proxy、Workbench 本身的登入、CSRF 防護、來源 allowlist 與 OAuth token encryption。

## 開發

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest --cov=ha_workbench
```

### Clean Code + BDD workflow

1. 先從 SDD 的 `FR-*`／`NFR-*` 寫出 Given／When／Then acceptance scenarios。
2. 建立會失敗的 focused test，讓 public behavior 成為重構護欄。
3. 用小函式、清楚命名和單一責任移除重複，並維持 component ownership。
4. 先跑 focused tests，再跑 Ruff 與完整 coverage gate。
5. 同步 issue、change specification、README／architecture 文件與 PR verification evidence。

本次流程的可複用模板在 [Change template](docs/sdd/change-template.md)。安全相關行為必須在
server boundary 測試；前端確認、mock 或手動測試都不能取代 backend regression test。

### Spec-Driven Development

- [SDD workflow](docs/sdd/README.md)：規格驅動流程與完成條件
- [Product requirements](docs/sdd/requirements.md)：具編號的需求與驗收依據
- [Technical design](docs/sdd/design.md)：介面、元件邊界與安全設計
- [Change template](docs/sdd/change-template.md)：單次變更的規格、設計、任務與驗證模板
- [Architecture](docs/ARCHITECTURE.md)／[Widget SDK](docs/WIDGET_SDK.md)：執行流程與 Widget 合約

Codex 使用 [AGENTS.md](AGENTS.md)，GitHub Copilot 使用
[repository instructions](.github/copilot-instructions.md)；兩者共用上述 SDD 基線。

## Open-source components

- Flask — BSD-3-Clause
- Flask-SocketIO — MIT
- HTTPX — BSD-3-Clause
- websocket-client — Apache-2.0
- Bootstrap — MIT
- GridStack.js — MIT
- Chart.js — MIT
- CodeMirror — MIT
- Lucide — ISC

本專案採用 [MIT License](LICENSE)。
