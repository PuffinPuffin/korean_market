# korean_market

공공데이터포털(`data.go.kr`) **금융위원회(1160100) V3 OpenAPI 4종**을 묶은 Python `FastMCP` 기반 로컬 MCP 서버입니다.

## 제공 도구 (총 12개)

| 서비스 (Base URL) | MCP 도구 | API 오퍼레이션 |
| :--- | :--- | :--- |
| `GetStockSecuritiesInfoService_V3` | `get_stock_price_info` | `/getStockPriceInfo_V3` |
| | `get_securities_price_info` | `/getSecuritiesPriceInfo_V3` |
| | `get_preemptive_right_securities_price_info` | `/getPreemptiveRightSecuritiesPriceInfo_V3` |
| | `get_preemptive_right_certificate_price_info` | `/getPreemptiveRightCertificatePriceInfo_V3` |
| `GetSecuritiesProductInfoService_V3` | `get_etf_price_info` | `/getETFPriceInfo_V3` |
| | `get_etn_price_info` | `/getETNPriceInfo_V3` |
| | `get_elw_price_info` | `/getELWPriceInfo_V3` |
| `GetKrxListedInfoService_V3` | `get_krx_listed_items` | `/getItemInfo_V3` |
| `GetStocIssuInfoService_V3` *(비상업·제2유형)* | `get_stock_issuance_history` | `/getStocIssuInfo_V3` |
| | `get_lockup_return_info` | `/getLockUpRetuInfo_V3` |
| | `get_stock_item_basic_info` | `/getItemBasiInfo_V3` |
| | `get_stock_issuance_status` | `/getStocIssuStat_V3` |

## 다른 PC에서 설치·연동 방법

> 공통 사전 조건: [`uv`](https://docs.astral.sh/uv/) 설치 (`winget install --id=astral-sh.uv -e` / macOS: `brew install uv`)  
> 인증키(`DATA_GO_KR_API_KEY`)는 저장소에 포함되지 않으며, 각 PC의 `~/.gemini/config/mcp_config.json` (또는 `.env`)에 직접 입력합니다.

### 방법 A. ZIP 다운로드 + `uv sync` (`git` 불필요, 권장)
1. GitHub 저장소에서 **`Code` → `Download ZIP`** 후 원하는 경로(예: `C:\Users\<사용자명>\korean_market`)에 압축 해제
2. 해당 폴더에서 실행:
   ```powershell
   uv sync
   ```
3. `~/.gemini/config/mcp_config.json`의 `mcpServers`에 아래 블록 추가 후 Antigravity 재시작:
   ```json
   "korean_market": {
     "command": "C:\\Users\\<사용자명>\\korean_market\\.venv\\Scripts\\python.exe",
     "args": [
       "C:\\Users\\<사용자명>\\korean_market\\server.py"
     ],
     "env": {
       "DATA_GO_KR_API_KEY": "여기에_DECODING_인증키_입력"
     }
   }
   ```
   *(macOS는 `command`를 `"/Users/<사용자명>/korean_market/.venv/bin/python"`으로 지정)*

### 방법 B. `git clone` + `uv sync` (코드 동기화용)
```powershell
git clone https://github.com/PuffinPuffin/korean_market.git
cd korean_market
uv sync
```
이후 방법 A의 3단계와 동일하게 `mcp_config.json`에 등록합니다.

### 방법 C. `uvx` 직접 실행 (로컬 폴더 없이 실행)
Private 저장소는 해당 PC에 `git` 및 GitHub 로그인(Credential Manager 또는 SSH 키)이 1회 설정되어 있어야 합니다.
```json
"korean_market": {
  "command": "uvx",
  "args": [
    "--from",
    "git+https://github.com/PuffinPuffin/korean_market",
    "korean_market"
  ],
  "env": {
    "DATA_GO_KR_API_KEY": "여기에_DECODING_인증키_입력"
  }
}
```

## 유의사항

- 4개 API 모두 실시간이 아니라 **일 1회(보통 T+1 영업일 오후 1시 이후)** 갱신됩니다.
- `GetStockSecuritiesInfoService_V3`: 2020-01-02 이후 KRX 비수정주가(원/주 단위).
- `GetStocIssuInfoService_V3`: `bas_dt` 필수, **공공누리 제2유형(출처표시, 상업적 이용금지)** — 상업 이용 시 한국예탁결제원 별도 계약 필요.
- 사내 프록시 환경의 TLS 오류 방지를 위해 `truststore`(OS 기본 인증서 저장소)를 사용합니다.
