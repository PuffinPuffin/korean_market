# korean_market

공공데이터포털(`data.go.kr`) **금융위원회(1160100) V3 OpenAPI 4종**을 묶은 Python `FastMCP` 기반 로컬 MCP 서버입니다.

## 데이터 출처 요약 (4개 OpenAPI)

모든 API는 **공공데이터포털(`apis.data.go.kr/1160100`)**을 통해 제공되며, 실시간이 아닌 **일 1회(보통 기준 영업일 T+1 오후 1시 이후)** 갱신됩니다.

| 서비스명 (`data.go.kr`) | Base URL | 제공 기관 (원천) | 공공누리 유형 | 주요 범위 / 갱신 |
| :--- | :--- | :--- | :--- | :--- |
| [금융위원회_주식시세정보](https://www.data.go.kr/data/15094808/openapi.do) | `GetStockSecuritiesInfoService_V3` | 금융위원회 (한국거래소 KRX) | 제1유형 (출처표시) | 일 1회 (T+1 13:00 이후)<br/>2020-01-02 이후 **비수정주가** |
| [금융위원회_증권상품시세정보](https://www.data.go.kr/data/15094806/openapi.do) | `GetSecuritiesProductInfoService_V3` | 금융위원회 (한국거래소 KRX) | 제1유형 (출처표시) | 일 1회 (T+1 13:00 이후) |
| [금융위원회_KRX상장종목정보](https://www.data.go.kr/data/15094775/openapi.do) | `GetKrxListedInfoService_V3` | 금융위원회 (한국거래소 KRX) | 제1유형 (출처표시) | 일 1회 (T+1 13:00 이후) |
| [금융위원회_주식발행정보](https://www.data.go.kr/data/15043423/openapi.do) | `GetStocIssuInfoService_V3` | 금융위원회 (한국예탁결제원 KSD) | **제2유형 (출처표시, 상업적 이용금지)** | 일 1회 (T+1 13:00 이후)<br/>`bas_dt` 필수 |

> **상업적 이용 주의**: `금융위원회_주식발행정보`(`GetStocIssuInfoService_V3`)는 **공공누리 제2유형(비상업)**이므로, 상업적 이용 시 한국예탁결제원(KSD) 증권정보부와 별도 이용 계약이 필요합니다.

---

## API별 상세 제공 데이터 & MCP 도구 (총 12개)

### 1. 금융위원회_주식시세정보 (`GetStockSecuritiesInfoService_V3`)
- **출처**: [data.go.kr/data/15094808/openapi.do](https://www.data.go.kr/data/15094808/openapi.do) · 금융위원회 / 원천: 한국거래소(KRX)
- **비고**: KRX 정규장 종가·비수정주가 기준 (가격·거래대금 `원`, 거래량 `주` 단위, 타 거래소 제외)

| MCP 도구 | API 오퍼레이션 | 주요 제공 데이터 (응답 필드) |
| :--- | :--- | :--- |
| `get_stock_price_info` | `/getStockPriceInfo_V3` | 상장 주식 일별 시세 — 기준일(`basDt`), 단축코드(`srtnCd`), ISIN(`isinCd`), 종목명(`itmsNm`), 시장구분(`mrktCtg`: KOSPI/KOSDAQ/KONEX), 종가(`clpr`), 대비(`vs`), 등락률(`fltRt`), 시/고/저가(`mkp`/`hipr`/`lopr`), 거래량(`trqu`), 거래대금(`trPrc`), 상장주식수(`lstgStCnt`), 시가총액(`mrktTotAmt`) |
| `get_securities_price_info` | `/getSecuritiesPriceInfo_V3` | 수익증권 일별 시세 — 기준일(`basDt`), 종목 식별자(`srtnCd`/`isinCd`/`itmsNm`), 시세·대비·등락률·시/고/저가·거래량·거래대금, 상장좌수(`stLstgCnt`), 시가총액(`mrktTotAmt`) |
| `get_preemptive_right_securities_price_info` | `/getPreemptiveRightSecuritiesPriceInfo_V3` | 신주인수권증권 일별 시세 — 시장구분(`mrktCtg`), 시세·거래량·거래대금·시가총액, 상장증권수(`lstgScrtCnt`), 행사가격(`exertPric`), 존속기간(`subtPdSttgDt`~`subtPdEdDt`), 목적주권 코드·명·종가(`purRgtScrtItmsCd`/`Nm`/`Clpr`) |
| `get_preemptive_right_certificate_price_info` | `/getPreemptiveRightCertificatePriceInfo_V3` | 신주인수권증서 일별 시세 — 시장구분(`mrktCtg`), 일별 시세·거래량·거래대금·시가총액, 목적주권 정보 *(거래 대상 없는 일자는 0건 반환)* |

### 2. 금융위원회_증권상품시세정보 (`GetSecuritiesProductInfoService_V3`)
- **출처**: [data.go.kr/data/15094806/openapi.do](https://www.data.go.kr/data/15094806/openapi.do) · 금융위원회 / 원천: 한국거래소(KRX)

| MCP 도구 | API 오퍼레이션 | 주요 제공 데이터 (응답 필드) |
| :--- | :--- | :--- |
| `get_etf_price_info` | `/getETFPriceInfo_V3` | ETF 일별 시세 — 시세·대비·등락률·시/고/저가·거래량·거래대금·시가총액, 순자산가치(`nav`), 상장좌수(`stLstgCnt`), 순자산총액(`nPptTotAmt`), 기초지수명·종가(`bssIdxIdxNm`/`bssIdxClpr`) |
| `get_etn_price_info` | `/getETNPriceInfo_V3` | ETN 일별 시세 — 시세·대비·등락률·시/고/저가·거래량·거래대금·시가총액, 지표가치(`indcVal`/`indcValTotAmt`), 상장증권수(`lstgScrtCnt`), 기초지수명·종가(`bssIdxIdxNm`/`bssIdxClpr`) |
| `get_elw_price_info` | `/getELWPriceInfo_V3` | ELW 일별 시세 — 시세·대비·시/고/저가·거래량·거래대금·시가총액, 상장증권수(`lstgScrtCnt`), 기초자산명·종가(`udasAstNm`/`udasAstClpr`) |

### 3. 금융위원회_KRX상장종목정보 (`GetKrxListedInfoService_V3`)
- **출처**: [data.go.kr/data/15094775/openapi.do](https://www.data.go.kr/data/15094775/openapi.do) · 금융위원회 / 원천: 한국거래소(KRX)

| MCP 도구 | API 오퍼레이션 | 주요 제공 데이터 (응답 필드) |
| :--- | :--- | :--- |
| `get_krx_listed_items` | `/getItemInfo_V3` | KRX 상장종목 마스터 — 기준일(`basDt`), 단축코드(`srtnCd`, 예: `A005930`), ISIN(`isinCd`), 시장구분(`mrktCtg`), 종목명(`itmsNm`), 법인등록번호(`crno`, 외국기업은 미존재 가능), 법인명(`corpNm`) — **주식발행정보 `crno` 연계용** |

### 4. 금융위원회_주식발행정보 (`GetStocIssuInfoService_V3`) — *공공누리 제2유형(비상업)*
- **출처**: [data.go.kr/data/15043423/openapi.do](https://www.data.go.kr/data/15043423/openapi.do) · 금융위원회 / 원천: 한국예탁결제원(KSD)
- **비고**: 4개 도구 모두 **`bas_dt`(기준일자, `YYYYMMDD`) 필수**, `crno`(법인등록번호) 또는 `stck_issu_cmpy_nm`(발행회사명)으로 필터링

| MCP 도구 | API 오퍼레이션 | 주요 제공 데이터 (응답 필드) |
| :--- | :--- | :--- |
| `get_stock_issuance_history` | `/getStocIssuInfo_V3` | 기준일별 주식발행 변동 내역 *(변동 없는 일자는 정상 `0건` 반환)* |
| `get_lockup_return_info` | `/getLockUpRetuInfo_V3` | 의무보호예수(락업) 반환정보 — 발행회사명(`stckIssuCmpyNm`), 단축코드(`itmsShrtnCd`), 시장구분(`lstgDcdNm`), 증권종류(`scrsItmsKcdNm`), 등록일(`lkupRegDt`), 반환일(`rsrnDt`), 반환주식수(`rsrnStckCnt`), 반환 후 잔량(`afrsRsqtCnt`), 보호예수 사유(`stckLblHoldRcdNm`), 총발행주식수(`lblProtTsumIssuStckCnt`) |
| `get_stock_item_basic_info` | `/getItemBasiInfo_V3` | 종목기본정보 — 법인등록번호(`crno`), ISIN(`isinCd`), 발행회사명(`stckIssuCmpyNm`), 단축코드(`itmsShrtnCd`), 증권종류(`scrsItmsKcdNm`), 액면가(`stckParPrc`), 발행주식수(`issuStckCnt`), 상장일/폐지일(`lstgDt`/`lstgAbolDt`), 예탁등록/해지일(`dpsgRegDt`/`dpsgCanDt`), 발행형태(`issuFrmtClsfNm`) |
| `get_stock_issuance_status` | `/getStocIssuStat_V3` | 주식발행현황 — 기준일(`basDt`), 법인등록번호(`crno`), 발행회사명(`stckIssuCmpyNm`), 보통주 발행주식수(`onskTisuCnt`), 우선주 발행주식수(`pfstTisuCnt`) |

---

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
