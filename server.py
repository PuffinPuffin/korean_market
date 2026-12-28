"""금융위원회(data.go.kr) V3 증권·주식·상장·발행 OpenAPI MCP 서버.

대상 서비스 (Base URL):
1. GetStockSecuritiesInfoService_V3  — 주식·수익증권·신주인수권증권·신주인수권증서 일별 시세
2. GetSecuritiesProductInfoService_V3 — ETF·ETN·ELW 일별 시세
3. GetKrxListedInfoService_V3         — KRX 상장종목 기본정보
4. GetStocIssuInfoService_V3          — 주식발행내역·의무보호예수반환·종목기본정보·주식발행현황
   (※ 공공누리 제2유형: 출처표시, 상업적 이용금지 — 상업 이용 시 한국예탁결제원 별도 계약 필요)

환경변수:
    DATA_GO_KR_API_KEY: 공공데이터포털 일반 인증키 (Decoding 키 권장, Encoding 키도 자동 보정)
"""

from __future__ import annotations

import os
import ssl
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import httpx
import truststore
from mcp.server.fastmcp import FastMCP

_SSL_CONTEXT = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

BASE_URL = "https://apis.data.go.kr/1160100"

SERVICES = {
    "stock": f"{BASE_URL}/GetStockSecuritiesInfoService_V3",
    "product": f"{BASE_URL}/GetSecuritiesProductInfoService_V3",
    "listed": f"{BASE_URL}/GetKrxListedInfoService_V3",
    "issuance": f"{BASE_URL}/GetStocIssuInfoService_V3",
}

mcp = FastMCP(
    "korean_market",
    instructions=(
        "금융위원회(data.go.kr) V3 OpenAPI 조회 서버입니다. "
        "모든 데이터는 실시간이 아니라 일 1회(보통 기준 영업일 T+1 오후 1시 이후) 갱신되며, "
        "주말·공휴일 조회 시 빈 결과가 반환될 수 있습니다. "
        "주식시세정보는 2020-01-02 이후 KRX 비수정주가 기준(원/주 단위)입니다. "
        "주식발행정보(GetStocIssuInfoService_V3)는 공공누리 제2유형(출처표시, 비상업적 이용)입니다."
    ),
)


def _load_api_key() -> str:
    """환경변수 또는 프로젝트 루트 .env에서 DATA_GO_KR_API_KEY를 읽습니다."""
    key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if key and not key.startswith("여기에_"):
        return unquote(key)

    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "DATA_GO_KR_API_KEY":
                val = v.strip().strip('"').strip("'")
                if val and not val.startswith("여기에_"):
                    return unquote(val)
    return ""


def _norm_date(value: str | None) -> str | None:
    """YYYY-MM-DD 등 구분자를 제거해 YYYYMMDD 형식으로 정규화합니다."""
    if value is None:
        return None
    cleaned = value.strip().replace("-", "").replace(".", "").replace("/", "")
    return cleaned or None


def _clean_params(mapping: dict[str, Any]) -> dict[str, Any]:
    """None 또는 빈 문자열 파라미터를 제거합니다."""
    out: dict[str, Any] = {}
    for k, v in mapping.items():
        if v is None:
            continue
        if isinstance(v, str):
            v = v.strip()
            if not v:
                continue
        out[k] = v
    return out


def _parse_xml_error(text: str) -> dict[str, str] | None:
    """공공데이터포털이 resultType=json에서도 반환하는 XML 오류 응답을 파싱합니다."""
    stripped = text.lstrip()
    if not stripped.startswith("<"):
        return None
    try:
        root = ET.fromstring(stripped)
    except ET.ParseError:
        return None

    err_msg = root.findtext(".//errMsg") or root.findtext(".//resultMsg") or ""
    reason_code = root.findtext(".//returnReasonCode") or root.findtext(".//resultCode") or ""
    auth_msg = root.findtext(".//returnAuthMsg") or ""
    if err_msg or reason_code or auth_msg:
        return {
            "code": reason_code,
            "message": auth_msg or err_msg,
            "detail": err_msg,
        }
    return None


async def _call_fsc(
    service_key: str,
    operation: str,
    params: dict[str, Any],
    *,
    num_of_rows: int = 20,
    page_no: int = 1,
    require_bas_dt: bool = False,
) -> dict[str, Any]:
    """금융위원회 V3 OpenAPI 공통 GET 호출 및 응답 정규화."""
    api_key = _load_api_key()
    if not api_key:
        return {
            "error": "MISSING_API_KEY",
            "message": (
                "DATA_GO_KR_API_KEY가 설정되지 않았습니다. "
                "~/.gemini/config/mcp_config.json의 korean_market env 또는 "
                "프로젝트 폴더의 .env에 공공데이터포털 Decoding 인증키를 입력해 주세요."
            ),
        }

    num_of_rows = max(1, min(int(num_of_rows), 1000))
    page_no = max(1, int(page_no))

    if require_bas_dt and not params.get("basDt"):
        return {
            "error": "MISSING_BAS_DT",
            "message": "이 API(GetStocIssuInfoService_V3)는 bas_dt(기준일자, YYYYMMDD) 입력이 필수입니다.",
        }

    url = f"{SERVICES[service_key]}/{operation}"
    query = _clean_params(params)
    query.update(
        {
            "serviceKey": api_key,
            "numOfRows": str(num_of_rows),
            "pageNo": str(page_no),
            "resultType": "json",
        }
    )

    try:
        async with httpx.AsyncClient(timeout=20.0, verify=_SSL_CONTEXT) as client:
            resp = await client.get(url, params=query)
    except httpx.TimeoutException:
        return {
            "error": "TIMEOUT",
            "message": f"API 요청 시간 초과(20초): {url}. 조회 조건(bas_dt, 종목명 등)을 좁혀 다시 시도해 주세요.",
        }
    except httpx.HTTPError as exc:
        return {
            "error": "HTTP_ERROR",
            "message": f"네트워크 오류: {exc}",
        }

    xml_err = _parse_xml_error(resp.text)
    if xml_err:
        return {
            "error": "API_GATEWAY_ERROR",
            "httpStatus": resp.status_code,
            "resultCode": xml_err["code"],
            "message": f"공공데이터포털 오류 ({xml_err['code']}): {xml_err['message']}",
            "url": url,
            "hint": (
                "SERVICE_KEY_IS_NOT_REGISTERED_ERROR인 경우 인증키(Decoding 키) 오타 또는 "
                "해당 API 활용신청 승인 직후 반영 대기(최대 1~2시간) 여부를 확인하세요."
            ),
        }

    if resp.status_code >= 400:
        return {
            "error": "HTTP_STATUS_ERROR",
            "httpStatus": resp.status_code,
            "message": resp.text[:500],
            "url": url,
        }

    try:
        payload = resp.json()
    except ValueError:
        return {
            "error": "INVALID_JSON",
            "httpStatus": resp.status_code,
            "message": f"JSON 파싱 실패 (응답 앞부분): {resp.text[:400]}",
            "url": url,
        }

    response = payload.get("response", {})
    header = response.get("header", {})
    result_code = str(header.get("resultCode", ""))
    result_msg = str(header.get("resultMsg", ""))
    if result_code and result_code != "00":
        return {
            "error": "API_ERROR",
            "resultCode": result_code,
            "message": result_msg,
            "url": url,
        }

    body = response.get("body", {})
    total_count = int(body.get("totalCount", 0) or 0)
    raw_items = body.get("items")
    if not raw_items or isinstance(raw_items, str):
        items: list[dict[str, Any]] = []
    elif isinstance(raw_items, dict):
        item_val = raw_items.get("item")
        if item_val is None or item_val == "":
            items = []
        elif isinstance(item_val, list):
            items = item_val
        elif isinstance(item_val, dict):
            items = [item_val]
        else:
            items = []
    elif isinstance(raw_items, list):
        items = raw_items
    else:
        items = []

    result: dict[str, Any] = {
        "service": SERVICES[service_key].rsplit("/", 1)[-1],
        "operation": operation,
        "totalCount": total_count,
        "pageNo": int(body.get("pageNo", page_no) or page_no),
        "numOfRows": int(body.get("numOfRows", num_of_rows) or num_of_rows),
        "returnedCount": len(items),
        "items": items,
    }
    if not items:
        result["notice"] = (
            "조회 결과가 없습니다. 주말·공휴일이거나 T+1 오후 1시 갱신 전일 수 있으며, "
            "종목명·법인등록번호(crno)·기준일자(bas_dt)를 조정해 다시 조회해 보세요."
        )
    return result


# ==============================================================================
# 1. 금융위원회_주식시세정보 (GetStockSecuritiesInfoService_V3)
# ==============================================================================


@mcp.tool()
async def get_stock_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    mrkt_cls: str | None = None,
    begin_mrkt_tot_amt: str | None = None,
    end_mrkt_tot_amt: str | None = None,
    begin_trqu: str | None = None,
    end_trqu: str | None = None,
    begin_tr_prc: str | None = None,
    end_tr_prc: str | None = None,
    begin_flt_rt: str | None = None,
    end_flt_rt: str | None = None,
    begin_lstg_st_cnt: str | None = None,
    end_lstg_st_cnt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """KRX 상장 주식 일별 시세 조회 (GetStockSecuritiesInfoService_V3/getStockPriceInfo_V3).

    2020-01-02 이후 KRX 비수정주가(원/주 단위) 제공. T+1 오후 1시 이후 갱신.
    - mrkt_cls: 시장구분 (예: KOSPI, KOSDAQ, KONEX)
    - extra_params: likeBasDt, beginVs, endVs 등 추가 Swagger 쿼리 파라미터 전달 가능
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "mrktCls": mrkt_cls,
        "beginMrktTotAmt": begin_mrkt_tot_amt,
        "endMrktTotAmt": end_mrkt_tot_amt,
        "beginTrqu": begin_trqu,
        "endTrqu": end_trqu,
        "beginTrPrc": begin_tr_prc,
        "endTrPrc": end_tr_prc,
        "beginFltRt": begin_flt_rt,
        "endFltRt": end_flt_rt,
        "beginLstgStCnt": begin_lstg_st_cnt,
        "endLstgStCnt": end_lstg_st_cnt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "stock",
        "getStockPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


@mcp.tool()
async def get_securities_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    begin_st_lstg_cnt: str | None = None,
    end_st_lstg_cnt: str | None = None,
    begin_mrkt_tot_amt: str | None = None,
    end_mrkt_tot_amt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """수익증권 일별 시세 조회 (GetStockSecuritiesInfoService_V3/getSecuritiesPriceInfo_V3).

    - extra_params: likeBasDt, beginVs, endVs, beginFltRt, endFltRt, beginTrqu, endTrqu, beginTrPrc, endTrPrc
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "beginStLstgCnt": begin_st_lstg_cnt,
        "endStLstgCnt": end_st_lstg_cnt,
        "beginMrktTotAmt": begin_mrkt_tot_amt,
        "endMrktTotAmt": end_mrkt_tot_amt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "stock",
        "getSecuritiesPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


@mcp.tool()
async def get_preemptive_right_securities_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    mrkt_ctg: str | None = None,
    pur_rgt_scrt_itms_nm: str | None = None,
    like_pur_rgt_scrt_itms_nm: str | None = None,
    like_pur_rgt_scrt_itms_cd: str | None = None,
    begin_lstg_scrt_cnt: str | None = None,
    end_lstg_scrt_cnt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """신주인수권증권 일별 시세 조회 (getPreemptiveRightSecuritiesPriceInfo_V3).

    - extra_params: likeBasDt, beginVs, endVs, beginFltRt, endFltRt, beginTrqu, endTrqu, beginTrPrc, endTrPrc, beginMrktTotAmt, endMrktTotAmt
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "mrktCtg": mrkt_ctg,
        "purRgtScrtItmsNm": pur_rgt_scrt_itms_nm,
        "likePurRgtScrtItmsNm": like_pur_rgt_scrt_itms_nm,
        "likePurRgtScrtItmsCd": like_pur_rgt_scrt_itms_cd,
        "beginLstgScrtCnt": begin_lstg_scrt_cnt,
        "endLstgScrtCnt": end_lstg_scrt_cnt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "stock",
        "getPreemptiveRightSecuritiesPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


@mcp.tool()
async def get_preemptive_right_certificate_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    mrkt_ctg: str | None = None,
    pur_rgt_scrt_itms_nm: str | None = None,
    like_pur_rgt_scrt_itms_nm: str | None = None,
    like_pur_rgt_scrt_itms_cd: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """신주인수권증서 일별 시세 조회 (getPreemptiveRightCertificatePriceInfo_V3).

    - extra_params: likeBasDt, beginVs, endVs, beginFltRt, endFltRt, beginTrqu, endTrqu, beginTrPrc, endTrPrc, beginMrktTotAmt, endMrktTotAmt
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "mrktCtg": mrkt_ctg,
        "purRgtScrtItmsNm": pur_rgt_scrt_itms_nm,
        "likePurRgtScrtItmsNm": like_pur_rgt_scrt_itms_nm,
        "likePurRgtScrtItmsCd": like_pur_rgt_scrt_itms_cd,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "stock",
        "getPreemptiveRightCertificatePriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


# ==============================================================================
# 2. 금융위원회_증권상품시세정보 (GetSecuritiesProductInfoService_V3)
# ==============================================================================


@mcp.tool()
async def get_etf_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    bss_idx_idx_nm: str | None = None,
    like_bss_idx_idx_nm: str | None = None,
    begin_nav: str | None = None,
    end_nav: str | None = None,
    begin_mrkt_tot_amt: str | None = None,
    end_mrkt_tot_amt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """ETF 일별 시세 조회 (GetSecuritiesProductInfoService_V3/getETFPriceInfo_V3).

    - bss_idx_idx_nm / like_bss_idx_idx_nm: 기초지수명
    - extra_params: likeBasDt, beginVs, endVs, beginFltRt, endFltRt, beginTrqu, endTrqu, beginTrPrc, endTrPrc
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "bssIdxIdxNm": bss_idx_idx_nm,
        "likeBssIdxIdxNm": like_bss_idx_idx_nm,
        "beginNav": begin_nav,
        "endNav": end_nav,
        "beginMrktTotAmt": begin_mrkt_tot_amt,
        "endMrktTotAmt": end_mrkt_tot_amt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "product",
        "getETFPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


@mcp.tool()
async def get_etn_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    bss_idx_idx_nm: str | None = None,
    like_bss_idx_idx_nm: str | None = None,
    begin_indc_val: str | None = None,
    end_indc_val: str | None = None,
    begin_mrkt_tot_amt: str | None = None,
    end_mrkt_tot_amt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """ETN 일별 시세 조회 (GetSecuritiesProductInfoService_V3/getETNPriceInfo_V3).

    - begin_indc_val / end_indc_val: 지표가치(IV) 범위
    - extra_params: likeBasDt, beginVs, endVs, beginFltRt, endFltRt, beginTrqu, endTrqu, beginTrPrc, endTrPrc
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "bssIdxIdxNm": bss_idx_idx_nm,
        "likeBssIdxIdxNm": like_bss_idx_idx_nm,
        "beginIndcVal": begin_indc_val,
        "endIndcVal": end_indc_val,
        "beginMrktTotAmt": begin_mrkt_tot_amt,
        "endMrktTotAmt": end_mrkt_tot_amt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "product",
        "getETNPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


@mcp.tool()
async def get_elw_price_info(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    udas_ast_nm: str | None = None,
    like_udas_ast_nm: str | None = None,
    begin_mrkt_tot_amt: str | None = None,
    end_mrkt_tot_amt: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """ELW 일별 시세 조회 (GetSecuritiesProductInfoService_V3/getELWPriceInfo_V3).

    - udas_ast_nm / like_udas_ast_nm: 기초자산명
    - extra_params: likeBasDt, beginVs, endVs, beginTrqu, endTrqu, beginTrPrc, endTrPrc
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "udasAstNm": udas_ast_nm,
        "likeUdasAstNm": like_udas_ast_nm,
        "beginMrktTotAmt": begin_mrkt_tot_amt,
        "endMrktTotAmt": end_mrkt_tot_amt,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "product",
        "getELWPriceInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


# ==============================================================================
# 3. 금융위원회_KRX상장종목정보 (GetKrxListedInfoService_V3)
# ==============================================================================


@mcp.tool()
async def get_krx_listed_items(
    bas_dt: str | None = None,
    begin_bas_dt: str | None = None,
    end_bas_dt: str | None = None,
    srtn_cd: str | None = None,
    like_srtn_cd: str | None = None,
    isin_cd: str | None = None,
    like_isin_cd: str | None = None,
    itms_nm: str | None = None,
    like_itms_nm: str | None = None,
    crno: str | None = None,
    corp_nm: str | None = None,
    like_corp_nm: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """KRX 상장종목 기본정보 조회 (GetKrxListedInfoService_V3/getItemInfo_V3).

    단축코드(srtnCd), 표준코드(isinCd), 시장구분(mrktCtg), 종목명(itmsNm), 법인등록번호(crno), 법인명(corpNm) 반환.
    외국기업은 국내 법인등록번호(crno)가 없을 수 있음.
    """
    params: dict[str, Any] = {
        "basDt": _norm_date(bas_dt),
        "beginBasDt": _norm_date(begin_bas_dt),
        "endBasDt": _norm_date(end_bas_dt),
        "srtnCd": srtn_cd,
        "likeSrtnCd": like_srtn_cd,
        "isinCd": isin_cd,
        "likeIsinCd": like_isin_cd,
        "itmsNm": itms_nm,
        "likeItmsNm": like_itms_nm,
        "crno": crno,
        "corpNm": corp_nm,
        "likeCorpNm": like_corp_nm,
    }
    if extra_params:
        params.update(extra_params)
    return await _call_fsc(
        "listed",
        "getItemInfo_V3",
        params,
        num_of_rows=num_of_rows,
        page_no=page_no,
    )


# ==============================================================================
# 4. 금융위원회_주식발행정보 (GetStocIssuInfoService_V3) — 공공누리 제2유형(비상업)
# ==============================================================================


@mcp.tool()
async def get_stock_issuance_history(
    bas_dt: str,
    crno: str | None = None,
    stck_issu_cmpy_nm: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
) -> dict[str, Any]:
    """주식발행내역 조회 (GetStocIssuInfoService_V3/getStocIssuInfo_V3).

    ※ 공공누리 제2유형(출처표시, 상업적 이용금지). bas_dt(YYYYMMDD) 필수.
    - crno: 법인등록번호 (get_krx_listed_items 결과의 crno로 연계 가능)
    - stck_issu_cmpy_nm: 주식발행회사명
    """
    return await _call_fsc(
        "issuance",
        "getStocIssuInfo_V3",
        {
            "basDt": _norm_date(bas_dt),
            "crno": crno,
            "stckIssuCmpyNm": stck_issu_cmpy_nm,
        },
        num_of_rows=num_of_rows,
        page_no=page_no,
        require_bas_dt=True,
    )


@mcp.tool()
async def get_lockup_return_info(
    bas_dt: str,
    crno: str | None = None,
    stck_issu_cmpy_nm: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
) -> dict[str, Any]:
    """의무보호예수반환정보 조회 (GetStocIssuInfoService_V3/getLockUpRetuInfo_V3).

    보호예수(락업) 해제·반환 물량 확인용. ※ 공공누리 제2유형(비상업). bas_dt(YYYYMMDD) 필수.
    """
    return await _call_fsc(
        "issuance",
        "getLockUpRetuInfo_V3",
        {
            "basDt": _norm_date(bas_dt),
            "crno": crno,
            "stckIssuCmpyNm": stck_issu_cmpy_nm,
        },
        num_of_rows=num_of_rows,
        page_no=page_no,
        require_bas_dt=True,
    )


@mcp.tool()
async def get_stock_item_basic_info(
    bas_dt: str,
    crno: str | None = None,
    stck_issu_cmpy_nm: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
) -> dict[str, Any]:
    """주식발행 종목기본정보 조회 (GetStocIssuInfoService_V3/getItemBasiInfo_V3).

    ※ 공공누리 제2유형(비상업). bas_dt(YYYYMMDD) 필수.
    """
    return await _call_fsc(
        "issuance",
        "getItemBasiInfo_V3",
        {
            "basDt": _norm_date(bas_dt),
            "crno": crno,
            "stckIssuCmpyNm": stck_issu_cmpy_nm,
        },
        num_of_rows=num_of_rows,
        page_no=page_no,
        require_bas_dt=True,
    )


@mcp.tool()
async def get_stock_issuance_status(
    bas_dt: str,
    crno: str | None = None,
    stck_issu_cmpy_nm: str | None = None,
    num_of_rows: int = 20,
    page_no: int = 1,
) -> dict[str, Any]:
    """주식발행현황 조회 (GetStocIssuInfoService_V3/getStocIssuStat_V3).

    액면가·발행주식수·상장/폐지일 등 현황 확인. ※ 공공누리 제2유형(비상업). bas_dt(YYYYMMDD) 필수.
    """
    return await _call_fsc(
        "issuance",
        "getStocIssuStat_V3",
        {
            "basDt": _norm_date(bas_dt),
            "crno": crno,
            "stckIssuCmpyNm": stck_issu_cmpy_nm,
        },
        num_of_rows=num_of_rows,
        page_no=page_no,
        require_bas_dt=True,
    )


def main() -> None:
    print("Starting korean_market (stdio)...", file=sys.stderr)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
