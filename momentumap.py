import re
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import streamlit as st
import yfinance as yf

# Streamlit 설정은 반드시 import 직후에 위치해야 함
st.set_page_config(page_title="미국 대형주 모멘텀 Top 30", page_icon="🚀", layout="wide")

try:
    from finvizfinance.screener.overview import Overview
except Exception:
    Overview = None  # finvizfinance 미설치/호환 문제 등으로 실패 시 폴백 동작


# -----------------------------
# 상수 영역
# -----------------------------
THEME_MAP: Dict[str, str] = {
    # AI / 반도체
    "Semiconductors": "AI / 반도체",
    "Semiconductor Equipment & Materials": "AI / 반도체",
    # 광통신 / AI 인프라
    "Electronic Components": "광통신 / AI 인프라",
    "Communication Equipment": "광통신 / AI 인프라",
    "Scientific & Technical Instruments": "광통신 / AI 인프라",
    # 소프트웨어 / 클라우드
    "Software - Infrastructure": "소프트웨어 / 클라우드",
    "Software - Application": "소프트웨어 / 클라우드",
    "Information Technology Services": "소프트웨어 / 클라우드",
    # 바이오 / 제약
    "Drug Manufacturers - General": "바이오 / 제약",
    "Drug Manufacturers - Specialty & Generic": "바이오 / 제약",
    "Biotechnology": "바이오 / 제약",
    # 에너지
    "Oil & Gas Integrated": "에너지",
    "Oil & Gas E&P": "에너지",
    "Oil & Gas Midstream": "에너지",
    # 원자력 / 에너지 전환
    "Uranium": "원자력 / 에너지 전환",
    "Utilities - Independent Power Producers": "원자력 / 에너지 전환",
    "Utilities - Regulated Electric": "원자력 / 에너지 전환",
    # 금융
    "Banks - Diversified": "금융",
    "Capital Markets": "금융",
    "Insurance - Diversified": "금융",
    "Financial Data & Stock Exchanges": "금융",
    # 방산 / 항공우주
    "Aerospace & Defense": "방산 / 항공우주",
    # 건설 / 인프라
    "Engineering & Construction": "건설 / 인프라",
    "Building Products & Equipment": "건설 / 인프라",
    # 소비재 / 리테일
    "Internet Retail": "소비재 / 리테일",
    "Discount Stores": "소비재 / 리테일",
    "Restaurants": "소비재 / 리테일",
}

# 섹터명 한국어 번역
SECTOR_KR: Dict[str, str] = {
    "Technology": "기술",
    "Healthcare": "헬스케어",
    "Financials": "금융",
    "Financial Services": "금융",
    "Consumer Cyclical": "경기소비재",
    "Consumer Defensive": "필수소비재",
    "Communication Services": "커뮤니케이션",
    "Industrials": "산업재",
    "Energy": "에너지",
    "Utilities": "유틸리티",
    "Real Estate": "부동산",
    "Basic Materials": "소재",
}

# 산업군(Industry) 한국어 번역
INDUSTRY_KR: Dict[str, str] = {
    "Semiconductors": "반도체",
    "Semiconductor Equipment & Materials": "반도체 장비·소재",
    "Software - Infrastructure": "인프라 소프트웨어",
    "Software - Application": "애플리케이션 소프트웨어",
    "Information Technology Services": "IT 서비스",
    "Electronic Components": "전자부품",
    "Communication Equipment": "통신장비",
    "Scientific & Technical Instruments": "과학·기술 장비",
    "Computer Hardware": "컴퓨터 하드웨어",
    "Consumer Electronics": "가전",
    "Electrical Equipment & Parts": "전기장비·부품",
    "Solar": "태양광",
    "Drug Manufacturers - General": "대형 제약",
    "Drug Manufacturers - Specialty & Generic": "특수·제네릭 제약",
    "Biotechnology": "바이오테크",
    "Medical Devices": "의료기기",
    "Medical Care Facilities": "의료시설",
    "Medical Instruments & Supplies": "의료기기·용품",
    "Diagnostics & Research": "진단·연구",
    "Health Information Services": "헬스 IT",
    "Oil & Gas Integrated": "종합 석유·가스",
    "Oil & Gas E&P": "석유·가스 탐사·생산",
    "Oil & Gas Midstream": "석유·가스 중류",
    "Oil & Gas Refining & Marketing": "석유 정제·유통",
    "Uranium": "우라늄",
    "Utilities - Independent Power Producers": "독립 발전",
    "Utilities - Regulated Electric": "규제 전력",
    "Utilities - Diversified": "복합 유틸리티",
    "Utilities - Renewable": "신재생 유틸리티",
    "Banks - Diversified": "대형 은행",
    "Banks - Regional": "지역 은행",
    "Capital Markets": "자본시장",
    "Insurance - Diversified": "종합 보험",
    "Insurance - Property & Casualty": "손해 보험",
    "Insurance - Life": "생명 보험",
    "Financial Data & Stock Exchanges": "금융 데이터·거래소",
    "Asset Management": "자산운용",
    "Credit Services": "신용 서비스",
    "Aerospace & Defense": "방산·항공우주",
    "Engineering & Construction": "건설·엔지니어링",
    "Building Products & Equipment": "건축자재·장비",
    "Specialty Industrial Machinery": "특수 산업기계",
    "Industrial Distribution": "산업 유통",
    "Farm & Heavy Construction Machinery": "농기계·중장비",
    "Railroads": "철도",
    "Trucking": "트럭 운송",
    "Integrated Freight & Logistics": "물류·화물",
    "Airlines": "항공사",
    "Internet Retail": "인터넷 리테일",
    "Discount Stores": "할인점",
    "Restaurants": "외식",
    "Specialty Retail": "전문 리테일",
    "Home Improvement Retail": "홈 인테리어 리테일",
    "Apparel Retail": "의류 리테일",
    "Beverages - Non - Alcoholic": "비알코올 음료",
    "Beverages - Brewers": "주류",
    "Packaged Foods": "가공식품",
    "Household & Personal Products": "생활용품",
    "Tobacco": "담배",
    "Internet Content & Information": "인터넷 콘텐츠",
    "Entertainment": "엔터테인먼트",
    "Electronic Gaming & Multimedia": "게임·멀티미디어",
    "Advertising Agencies": "광고",
    "Telecom Services": "통신 서비스",
    "Data Storage": "데이터 스토리지",
    "Gold": "금",
    "Silver": "은",
    "Copper": "구리",
    "Steel": "철강",
    "Specialty Chemicals": "특수 화학",
    "Chemicals": "화학",
    "Metal Fabrication": "금속 가공",
    "Other Precious Metals & Mining": "귀금속·광업",
    "Aluminum": "알루미늄",
    "Auto Manufacturers": "자동차 제조",
    "Resorts & Casinos": "리조트·카지노",
    "Lodging": "숙박",
    "Travel Services": "여행 서비스",
    "Waste Management": "폐기물 관리",
    "Conglomerates": "복합 기업",
}


def _tr_sector(s: str) -> str:
    """섹터명을 한국어로 번역. 매핑에 없으면 원문 반환."""
    return SECTOR_KR.get(str(s).strip(), str(s).strip())


def _tr_industry(s: str) -> str:
    """산업군명을 한국어로 번역. 매핑에 없으면 원문 반환."""
    return INDUSTRY_KR.get(str(s).strip(), str(s).strip())

# finvizfinance 실패 시 사용할 폴백 티커 리스트(최소 200개 이상)
FALLBACK_TICKERS: List[str] = [
    # 사용자가 반드시 포함하라고 지정한 종목들
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "TSLA",
    "BRK-B",
    "LLY",
    "AVGO",
    "JPM",
    "V",
    "UNH",
    "XOM",
    "MA",
    "JNJ",
    "COST",
    "HD",
    "PG",
    "ABBV",
    "MRK",
    "NFLX",
    "CRM",
    "AMD",
    "ORCL",
    "BAC",
    "ADBE",
    "CSCO",
    "ACN",
    "LIN",
    "TMO",
    "MCD",
    "PEP",
    "ABT",
    "DHR",
    "TXN",
    "NEE",
    "PM",
    "ISRG",
    "QCOM",
    "GE",
    "AMGN",
    "INTU",
    "AMAT",
    "BKNG",
    "HON",
    "UNP",
    "REGN",
    "LRCX",
    "VRTX",
    "MS",
    "GS",
    "BLK",
    "LOW",
    "SYK",
    "ADP",
    "MDLZ",
    "SCHW",
    "PLD",
    "CB",
    "CI",
    "SO",
    "KLAC",
    "DUK",
    "CME",
    "CL",
    "ICE",
    "MCK",
    "APH",
    "CMG",
    "WELL",
    "PH",
    "NOC",
    "ITW",
    "SLB",
    "CVX",
    "WMT",
    "IBM",
    "NOW",
    "DE",
    "SNPS",
    "CDNS",
    "PANW",
    "FTNT",
    "CRWD",
    "MRVL",
    "ABNB",
    "UBER",
    "DASH",
    "COIN",
    "PLTR",
    "ARM",
    "SMCI",
    "VST",
    "CEG",
    "TRGP",
    "LNG",
    # 추가: S&P500 / NASDAQ100 대형주 위주(중복/일부 변동 가능)
    "GOOG",
    "BRK-A",
    "KO",
    "PFE",
    "CSX",
    "RTX",
    "LMT",
    "BA",
    "CAT",
    "MMM",
    "NKE",
    "SBUX",
    "T",
    "VZ",
    "TMUS",
    "CMCSA",
    "DIS",
    "WBD",
    "INTC",
    "MU",
    "ADI",
    "NXPI",
    "ASML",
    "TSM",
    "SHOP",
    "SQ",
    "PYPL",
    "SPGI",
    "MSCI",
    "AXP",
    "BK",
    "TFC",
    "PNC",
    "USB",
    "C",
    "WFC",
    "AIG",
    "PGR",
    "TRV",
    "ALL",
    "MET",
    "PRU",
    "AON",
    "MMC",
    "AJG",
    "CNC",
    "HUM",
    "ELV",
    "VRTX",
    "GILD",
    "BMY",
    "AMGN",
    "BIIB",
    "ZTS",
    "MDT",
    "BSX",
    "EW",
    "BDX",
    "ILMN",
    "IDXX",
    "MRNA",
    "PODD",
    "TGT",
    "KR",
    "DG",
    "DLTR",
    "ROST",
    "TJX",
    "KHC",
    "GIS",
    "KDP",
    "MNST",
    "KMB",
    "CHD",
    "CLX",
    "WBA",
    "CVS",
    "HCA",
    "CARR",
    "TT",
    "ETN",
    "EMR",
    "ROP",
    "CTAS",
    "FAST",
    "PCAR",
    "ODFL",
    "NSC",
    "CSGP",
    "RSG",
    "WM",
    "WEC",
    "AEP",
    "SRE",
    "EXC",
    "XEL",
    "ED",
    "EIX",
    "PEG",
    "D",
    "NEM",
    "FCX",
    "NUE",
    "STLD",
    "MLM",
    "VMC",
    "DD",
    "DOW",
    "LYB",
    "SHW",
    "APD",
    "ECL",
    "PPG",
    "HES",
    "COP",
    "EOG",
    "PXD",
    "OXY",
    "MPC",
    "PSX",
    "VLO",
    "KMI",
    "WMB",
    "OKE",
    "EPD",
    "ENPH",
    "FSLR",
    "TSLA",
    "RIVN",
    "LCID",
    "GM",
    "F",
    "LULU",
    "MAR",
    "HLT",
    "RCL",
    "CCL",
    "NCLH",
    "DAL",
    "UAL",
    "AAL",
    "CPRT",
    "EBAY",
    "ETSY",
    "PINS",
    "SNAP",
    "RDDT",
    "SPOT",
    "ROKU",
    "TTWO",
    "EA",
    "ATVI",
    "NET",
    "DDOG",
    "MDB",
    "SNOW",
    "ZS",
    "OKTA",
    "TEAM",
    "WDAY",
    "INTU",
    "UBNT",
    "ANET",
    "HPE",
    "DELL",
    "HPQ",
    "STX",
    "WDC",
    "ZS",
    "GFS",
    "ON",
    "TER",
    "MPWR",
    "QRVO",
    "SWKS",
    "AVGO",
    "CSCO",
    "VRSK",
    "FTV",
    "GLW",
    "TEL",
    "JCI",
    "AME",
    "IT",
    "GPN",
    "FIS",
    "FI",
    "PAYX",
    "DOV",
    "IR",
    "XYL",
    "EFX",
    "IQV",
    "A",
    "KEYS",
    "MSI",
    "TRMB",
    "HUBS",
    "DOCU",
    "ZM",
    "AI",
    "PATH",
    "U",
    "RBLX",
    "SPG",
    "O",
    "AMT",
    "CCI",
    "EQIX",
    "DLR",
    "PSA",
    "VTR",
    "AVB",
    "EQR",
    "MAA",
    "EXR",
    "IRM",
    "ARE",
    "BXP",
    "K",
    "SYY",
    "CPB",
    "CAG",
    "HSY",
    "TSN",
    "HPE",
    "ORLY",
    "AZO",
    "GWW",
    "LEN",
    "DHI",
    "NVR",
    "PHM",
    "TOL",
    "LVS",
    "WYNN",
    "MGM",
    "VRSN",
    "CHTR",
    "TTD",
    "APP",
    "LYFT",
    "ABNB",
    "BKNG",
    "GRMN",
    "WAT",
    "MTD",
    "CTSH",
    "HIG",
    "KNSL",
    "ARES",
    "KKR",
    "BX",
    "APO",
    "TSLA",
    "NVDA",
    "AMD",
    "INTC",
    "QCOM",
    "AMAT",
    "LRCX",
    "KLAC",
    "ASML",
    "TSM",
    "ADBE",
    "CRM",
    "NOW",
    "ORCL",
    "SAP",
    "SONY",
    "BABA",
    "PDD",
    "JD",
    "TM",
    "HMC",
    "NVO",
    "AZN",
    "SHEL",
    "BP",
    "RY",
    "TD",
    "ENB",
    "BNS",
    "SHOP",
]

MOMENTUM_LOOKBACK: Dict[str, int] = {
    "52주 (1년)": 252,
    "26주 (6개월)": 126,
    "13주 (3개월)": 63,
    "4주 (1개월)": 20,
}


# -----------------------------
# 유틸리티
# -----------------------------
def _chunk_list(items: List[str], size: int) -> List[List[str]]:
    """리스트를 size 단위로 쪼개는 유틸 함수."""
    return [items[i : i + size] for i in range(0, len(items), size)]


def _normalize_key(s: str) -> str:
    """컬럼명 비교를 위해 소문자/특수문자 제거 형태로 정규화."""
    return re.sub(r"[^a-z0-9]+", "", str(s).strip().lower())


def _find_col(df: pd.DataFrame, keywords: List[str]) -> Optional[str]:
    """DataFrame에서 특정 키워드를 포함하는 컬럼을 유연하게 찾는다."""
    if df is None or df.empty:
        return None
    keyset = set(keywords)
    for col in df.columns:
        nk = _normalize_key(col)
        for kw in keyset:
            if kw in nk:
                return col
    return None


def _normalize_industry_name(industry: str) -> str:
    """산업군 문자열을 THEME_MAP과의 매칭 확률을 높이기 위해 최소한으로 정규화."""
    s = "" if industry is None else str(industry).strip()
    if not s:
        return ""
    s = s.replace("—", "-").replace("–", "-")
    s = re.sub(r"\s*-\s*", " - ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_market_cap_to_b(value: object) -> Optional[float]:
    """시가총액 표기(예: 1.2T, 150.5B, 900M)를 '10억 달러(Billion)' 단위 float로 변환."""
    if value is None:
        return None
    s = str(value).strip()
    if s in {"", "-", "nan", "None"}:
        return None

    # 이미 숫자로 들어오는 경우(예: yfinance info의 정수 USD)
    if isinstance(value, (int, float)) and pd.notna(value):
        # USD로 가정하고 Billion 단위로 변환
        return float(value) / 1e9

    m = re.match(r"^\s*([0-9]*\.?[0-9]+)\s*([TMBK]?)\s*$", s, re.IGNORECASE)
    if not m:
        return None

    num = float(m.group(1))
    unit = m.group(2).upper()

    if unit == "T":
        return num * 1000.0
    if unit == "B" or unit == "":
        return num
    if unit == "M":
        return num / 1000.0
    if unit == "K":
        return num / 1_000_000.0
    return None


def _format_market_cap_b(billion: Optional[float]) -> str:
    """Billion 단위 시총을 '$XX.XB' 포맷으로 변환."""
    if billion is None or pd.isna(billion):
        return ""
    return f"${billion:.1f}B"


def _format_return_pct(x: Optional[float]) -> str:
    """수익률(%)를 소수점 1자리 + %로 포맷."""
    if x is None or pd.isna(x):
        return ""
    return f"{x:.1f}%"


def _to_yahoo_ticker(ticker: str) -> str:
    """Finviz의 점(.) 표기 클래스주 등을 Yahoo Finance(yfinance) 호환 형태로 변환."""
    t = str(ticker).strip().upper()
    # Finviz: BRK.B / BF.B 형태 -> Yahoo: BRK-B / BF-B 형태로 변환
    t = t.replace(".", "-")
    return t


# -----------------------------
# 1) 유니버스 수집
# -----------------------------
@st.cache_data(ttl=3600)
def get_universe() -> pd.DataFrame:
    """미국 상장 종목 중 시가총액 $10B 이상 유니버스를 수집하여 반환한다.

    우선순위:
    1) finvizfinance로 Market Cap 필터 Large + Mega를 각각 호출 후 concat
    2) 실패 시 FALLBACK_TICKERS(하드코딩)에서 yfinance로 시총 확인 후 $10B 이상만 필터

    반환 컬럼: [Ticker, Company, Sector, Industry, Market Cap]
    """
    # 1순위: finvizfinance
    if Overview is not None:
        try:
            def _fetch_finviz(market_cap_filter_value: str) -> pd.DataFrame:
                """Finviz Overview screener에서 특정 Market Cap 필터로 데이터를 가져온다."""
                foverview = Overview()
                foverview.set_filter(filters_dict={"Market Cap.": market_cap_filter_value})
                df = foverview.screener_view(limit=100000, verbose=0, sleep_sec=1)
                return df if isinstance(df, pd.DataFrame) else pd.DataFrame()

            df_large = _fetch_finviz("Large ($10bln to $200bln)")
            df_mega = _fetch_finviz("Mega ($200bln and more)")
            raw = pd.concat([df_large, df_mega], ignore_index=True)

            if raw.empty:
                raise RuntimeError("Finviz 데이터가 비어 있습니다.")

            # 컬럼 매핑(유연하게 처리)
            col_ticker = _find_col(raw, ["ticker", "symbol"])
            col_company = _find_col(raw, ["company", "name"])
            col_sector = _find_col(raw, ["sector"])
            col_industry = _find_col(raw, ["industry"])
            col_mcap = _find_col(raw, ["marketcap", "mktcap", "marketcap."])

            missing = [c for c in [col_ticker, col_company, col_sector, col_industry, col_mcap] if c is None]
            if missing:
                raise RuntimeError("Finviz 컬럼 매핑에 실패했습니다(컬럼명 변경 가능).")

            out = pd.DataFrame(
                {
                    "Ticker": raw[col_ticker].astype(str).map(_to_yahoo_ticker),
                    "Company": raw[col_company].astype(str).str.strip(),
                    "Sector": raw[col_sector].astype(str).str.strip(),
                    "Industry": raw[col_industry].astype(str).map(_normalize_industry_name),
                    "_mcap_b": raw[col_mcap].apply(_parse_market_cap_to_b),
                }
            )

            out = out.dropna(subset=["Ticker", "_mcap_b"])
            out = out[out["_mcap_b"] >= 10.0]
            out["Market Cap"] = out["_mcap_b"].apply(_format_market_cap_b)

            out = (
                out.sort_values("_mcap_b", ascending=False, na_position="last")
                .drop(columns=["_mcap_b"])
                .drop_duplicates(subset=["Ticker"])
            )

            # 반환 컬럼 정렬
            out = out[["Ticker", "Company", "Sector", "Industry", "Market Cap"]].reset_index(drop=True)
            return out

        except Exception as e:
            # finviz 실패 시 폴백으로 넘어가며, 사용자에게는 UI에서 안내
            st.warning(f"⚠️ Finviz 유니버스 수집 실패 → 폴백 리스트 사용: {e}")

    # 2순위: 폴백(하드코딩 티커 + yfinance 시총 확인)
    rows: List[Dict[str, object]] = []
    unique = list(dict.fromkeys([_to_yahoo_ticker(t) for t in FALLBACK_TICKERS if str(t).strip()]))

    # yfinance 호출은 무거울 수 있으므로 배치로 처리
    for batch in _chunk_list(unique, 50):
        try:
            tickers_obj = yf.Tickers(" ".join(batch))
        except Exception:
            # yf.Tickers 생성 자체가 실패하면 개별로라도 시도
            tickers_obj = None

        for t in batch:
            try:
                ticker_obj = tickers_obj.tickers.get(t) if tickers_obj is not None else yf.Ticker(t)

                # 1) 빠른 시총 시도
                mcap_usd = None
                try:
                    fi = getattr(ticker_obj, "fast_info", {}) or {}
                    mcap_usd = fi.get("marketCap")
                except Exception:
                    mcap_usd = None

                # 2) fast_info에 없으면 info 시도(비용 큼)
                info = {}
                if mcap_usd is None:
                    try:
                        info = ticker_obj.info or {}
                        mcap_usd = info.get("marketCap")
                    except Exception:
                        mcap_usd = None
                        info = {}

                if mcap_usd is None:
                    continue

                mcap_b = _parse_market_cap_to_b(mcap_usd)
                if mcap_b is None or mcap_b < 10.0:
                    continue

                # 시총 기준 통과한 종목만 상세 정보 보강
                if not info:
                    try:
                        info = ticker_obj.info or {}
                    except Exception:
                        info = {}

                company = info.get("shortName") or info.get("longName") or ""
                sector = info.get("sector") or ""
                industry = _normalize_industry_name(info.get("industry") or "")

                rows.append(
                    {
                        "Ticker": t,
                        "Company": str(company).strip(),
                        "Sector": str(sector).strip(),
                        "Industry": str(industry).strip(),
                        "Market Cap": _format_market_cap_b(mcap_b),
                        "_mcap_b": mcap_b,
                    }
                )
            except Exception:
                continue

        # 과도한 호출 방지용(환경에 따라 조절 가능)
        time.sleep(0.2)

    if not rows:
        st.warning("⚠️ 폴백 유니버스에서도 유효한 종목을 찾지 못했습니다.")
        return pd.DataFrame(columns=["Ticker", "Company", "Sector", "Industry", "Market Cap"])

    out = pd.DataFrame(rows).drop_duplicates(subset=["Ticker"])
    out = out.sort_values("_mcap_b", ascending=False).drop(columns=["_mcap_b"]).reset_index(drop=True)
    return out[["Ticker", "Company", "Sector", "Industry", "Market Cap"]]


# -----------------------------
# 2) 가격 데이터 수집
# -----------------------------
@st.cache_data(ttl=300)
def get_price_data(tickers: Tuple[str, ...]) -> pd.DataFrame:
    """yfinance.download로 1년치(자동조정) 종가 데이터를 배치(50개)로 수집한다.

    - 종목 수가 많으므로 50개씩 나눠서 다운로드
    - 실패한 종목은 건너뛰고 진행
    - 반환: 종가(Close) DataFrame (index=날짜, columns=티커)
    """
    tickers_list = [t for t in tickers if str(t).strip()]
    if not tickers_list:
        return pd.DataFrame()

    frames: List[pd.DataFrame] = []

    for batch in _chunk_list(tickers_list, 50):
        try:
            df = yf.download(
                tickers=batch,
                period="15mo",
                auto_adjust=True,
                progress=False,
                threads=True,
            )

            if df is None or df.empty:
                continue

            # yfinance 반환값의 MultiIndex columns 처리 주의
            if isinstance(df.columns, pd.MultiIndex):
                if "Close" not in df.columns.get_level_values(0):
                    continue
                close = df["Close"].copy()
            else:
                # 단일 티커인 경우 columns가 ['Open','High','Low','Close','Volume'] 형태
                if "Close" not in df.columns:
                    continue
                # 배치가 1개일 확률이 높지만, 혹시 대비하여 첫 티커를 컬럼명으로 사용
                col_name = batch[0]
                close = df[["Close"]].rename(columns={"Close": col_name})

            # 실패/결측이 많은 종목 제거
            close = close.dropna(axis=1, how="all")
            if not close.empty:
                frames.append(close)

        except Exception as e:
            st.warning(f"⚠️ 가격 데이터 다운로드 실패(배치 일부 건너뜀): {e}")
            continue

        # API/네트워크 부담 완화
        time.sleep(0.2)

    if not frames:
        return pd.DataFrame()

    out = pd.concat(frames, axis=1)
    out = out.loc[:, ~out.columns.duplicated()].sort_index()
    out = out.dropna(how="all")
    return out


# -----------------------------
# 3) 모멘텀 계산
# -----------------------------
def calc_momentum(universe_df: pd.DataFrame, close_df: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """유니버스와 종가 데이터로 모멘텀(수익률 %)을 계산해 상위 30개를 반환한다.

    - 수익률(%) = (현재 종가 − N거래일 전 종가) / N거래일 전 종가 × 100
    - 데이터 부족 종목(거래일 수 미달)은 자동 제외
    - 내림차순 정렬 후 상위 30개 추출
    - 반환 컬럼: [Ticker, Company, Sector, Industry, Market Cap, Return(%)]
    """
    if universe_df is None or universe_df.empty:
        return pd.DataFrame(columns=["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"])
    if close_df is None or close_df.empty:
        return pd.DataFrame(columns=["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"])

    tickers = [t for t in universe_df["Ticker"].astype(str).tolist() if t in close_df.columns]
    if not tickers:
        return pd.DataFrame(columns=["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"])

    records: List[Dict[str, object]] = []

    for t in tickers:
        try:
            s = close_df[t].dropna()
            if len(s) < lookback + 1:
                continue
            last = float(s.iloc[-1])
            past = float(s.iloc[-(lookback + 1)])
            if past == 0:
                continue
            ret = (last - past) / past * 100.0
            records.append({"Ticker": t, "Return(%)": ret})
        except Exception:
            continue

    if not records:
        return pd.DataFrame(columns=["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"])

    ret_df = pd.DataFrame(records)
    merged = pd.merge(universe_df, ret_df, on="Ticker", how="inner")

    merged = merged.sort_values("Return(%)", ascending=False).head(30).reset_index(drop=True)
    merged = merged[["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"]]
    return merged


# -----------------------------
# 4) 모멘텀 바 차트
# -----------------------------
def plot_momentum_bar(top_df: pd.DataFrame) -> "px.Figure":
    """Top 30 모멘텀을 Plotly 가로 바 차트로 시각화한다.

    - Y축: 티커(수익률 낮은 순 → 높은 순, 가장 높은 게 맨 위)
    - X축: 수익률(%)
    - 섹터별 색상 구분
    - 호버: 종목명/티커/섹터/산업/시총/수익률
    - 높이: 800px
    - template: plotly_white
    """
    if top_df is None or top_df.empty:
        fig = px.bar(title="데이터가 없습니다.")
        fig.update_layout(template="plotly_white", height=800)
        return fig

    df = top_df.copy()
    df = df.sort_values("Return(%)", ascending=True)
    df["Sector"] = df["Sector"].map(_tr_sector)
    df["Industry"] = df["Industry"].map(_tr_industry)
    category_order = df["Ticker"].tolist()

    fig = px.bar(
        df,
        x="Return(%)",
        y="Ticker",
        orientation="h",
        color="Sector",
        template="plotly_white",
        height=800,
        custom_data=["Company", "Sector", "Industry", "Market Cap"],
    )
    fig.update_layout(
        yaxis=dict(categoryorder="array", categoryarray=category_order),
        xaxis_title="수익률(%)",
        yaxis_title="티커",
        legend_title="섹터",
        margin=dict(l=10, r=10, t=40, b=10),
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "티커: %{y}<br>"
            "섹터: %{customdata[1]}<br>"
            "산업: %{customdata[2]}<br>"
            "시총: %{customdata[3]}<br>"
            "수익률: %{x:.1f}%<extra></extra>"
        )
    )
    return fig


# -----------------------------
# 5) 테마 자동 그룹핑
# -----------------------------
def auto_group_themes(top_df: pd.DataFrame) -> List[Dict[str, object]]:
    """Top 30 종목을 Industry 기반으로 자동 그룹핑하고, THEME_MAP으로 테마명을 보정한다.

    알고리즘:
    1) Top 30의 Industry 추출
    2) THEME_MAP에 있으면 매핑된 한국어 테마 사용
    3) 없으면 원본 Industry 사용
    4) 같은 테마에 2개 이상 종목 → 하나의 그룹
    5) 1개만 있는 테마 → '기타 모멘텀 리더'로 합침
    6) 그룹 정보: 그룹명, 포함 종목 DF, 평균 수익률, 종목 수
    7) 평균 수익률 내림차순으로 정렬
    """
    if top_df is None or top_df.empty:
        return []

    df = top_df.copy()

    def _theme_for_industry(ind: str) -> str:
        # THEME_MAP에 있으면 한국어 테마, 없으면 산업군 한국어 번역, 그것도 없으면 원문
        mapped = THEME_MAP.get(str(ind).strip())
        if mapped:
            return mapped
        return INDUSTRY_KR.get(str(ind).strip(), str(ind).strip())

    df["Theme"] = df["Industry"].map(_theme_for_industry)

    groups = []
    singles = []

    for theme_name, g in df.groupby("Theme", dropna=False):
        g2 = g.sort_values("Return(%)", ascending=False).reset_index(drop=True)
        if len(g2) >= 2:
            groups.append(
                {
                    "group_name": str(theme_name),
                    "tickers_df": g2[["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"]],
                    "avg_return": float(g2["Return(%)"].mean()),
                    "count": int(len(g2)),
                }
            )
        else:
            singles.append(g2)

    if singles:
        single_df = pd.concat(singles, ignore_index=True)
        groups.append(
            {
                "group_name": "기타 모멘텀 리더",
                "tickers_df": single_df[["Ticker", "Company", "Sector", "Industry", "Market Cap", "Return(%)"]],
                "avg_return": float(single_df["Return(%)"].mean()),
                "count": int(len(single_df)),
            }
        )

    groups = sorted(groups, key=lambda x: x["avg_return"], reverse=True)
    return groups


# -----------------------------
# 6) 테마 그룹 카드 UI
# -----------------------------
def render_group_cards(groups: List[Dict[str, object]]) -> None:
    """테마 그룹 정보를 카드 형태로 렌더링한다."""
    if not groups:
        st.info("표시할 테마 그룹이 없습니다.")
        return

    for idx, g in enumerate(groups):
        group_name = str(g.get("group_name", ""))
        tickers_df = g.get("tickers_df", pd.DataFrame())
        avg_return = g.get("avg_return", None)
        count = g.get("count", 0)

        with st.container(border=True):
            st.markdown(f"### {group_name}")

            if isinstance(tickers_df, pd.DataFrame) and not tickers_df.empty:
                ticker_tags = " · ".join(tickers_df["Ticker"].astype(str).tolist())
            else:
                ticker_tags = ""

            st.caption(ticker_tags)

            c1, c2 = st.columns(2)
            c1.metric("종목 수", f"{int(count)}개")
            c2.metric("평균 수익률", _format_return_pct(avg_return))

            if isinstance(tickers_df, pd.DataFrame) and not tickers_df.empty:
                display_tdf = tickers_df.copy()
                display_tdf["Sector"] = display_tdf["Sector"].map(_tr_sector)
                display_tdf["Industry"] = display_tdf["Industry"].map(_tr_industry)
                display_tdf.index = range(1, len(display_tdf) + 1)
                st.dataframe(
                    display_tdf,
                    use_container_width=True,
                    height=200,
                    column_config={
                        "Return(%)": st.column_config.NumberColumn("수익률(%)", format="%.1f"),
                    },
                )

            memo_key = f"memo_{idx}_{re.sub(r'[^a-zA-Z0-9_]+', '_', group_name)}"
            st.text_area(f"📝 {group_name} 내러티브 메모", key=memo_key, placeholder="여기에 메모를 입력하세요...")


# -----------------------------
# UI 구성
# -----------------------------
def _render_sidebar() -> Tuple[str, bool]:
    """사이드바 UI를 구성하고 모멘텀 기간/새로고침 여부를 반환한다."""
    st.sidebar.title("⚙️ 설정")
    period_label = st.sidebar.radio(
        "📅 모멘텀 기간",
        ["52주 (1년)", "26주 (6개월)", "13주 (3개월)", "4주 (1개월)"],
        index=0,
    )

    refresh_clicked = st.sidebar.button("🔄 데이터 새로고침", use_container_width=True)
    if refresh_clicked:
        st.cache_data.clear()
        st.rerun()

    st.sidebar.divider()
    st.sidebar.caption("데이터 출처: Finviz(finance) · Yahoo Finance(yfinance)")
    st.sidebar.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    return period_label, refresh_clicked


def _display_top_metrics(top_df: pd.DataFrame, universe_count: int) -> None:
    """상단 KPI 카드 3개를 표시한다."""
    c1, c2, c3 = st.columns(3)

    if top_df is not None and not top_df.empty:
        top1 = top_df.iloc[0]
        top1_label = f"{top1['Ticker']} ({_format_return_pct(top1['Return(%)'])})"
        avg_ret = float(top_df["Return(%)"].mean())
    else:
        top1_label = "-"
        avg_ret = None

    c1.metric("🥇 Top 1 종목", top1_label)
    c2.metric("📊 평균 수익률 (Top 30)", _format_return_pct(avg_ret))
    c3.metric("🔍 분석 대상", f"{int(universe_count)}개")


def _safe_table_df(df: pd.DataFrame) -> pd.DataFrame:
    """표시에 적합하도록 최소한의 전처리를 수행한다."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out["Return(%)"] = pd.to_numeric(out["Return(%)"], errors="coerce")
    out["Sector"] = out["Sector"].map(_tr_sector)
    out["Industry"] = out["Industry"].map(_tr_industry)
    return out


def main() -> None:
    """메인 앱 엔트리포인트."""
    period_label, _ = _render_sidebar()
    lookback = MOMENTUM_LOOKBACK.get(period_label, 252)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    st.title("🚀 미국 대형주 모멘텀 Top 30")
    st.caption(f"기준: {period_label} 수익률 | 대상: 시총 $10B 이상 | 업데이트: {now_str}")

    with st.spinner("데이터를 불러오는 중..."):
        universe_df = get_universe()

        if universe_df is None or universe_df.empty:
            st.warning("⚠️ 유니버스 데이터를 가져오지 못했습니다. 잠시 후 다시 시도하세요.")
            return

        tickers = tuple(universe_df["Ticker"].astype(str).tolist())
        close_df = get_price_data(tickers)

        if close_df is None or close_df.empty:
            st.warning("⚠️ 가격 데이터를 가져오지 못했습니다. 잠시 후 다시 시도하세요.")
            return

        top_df = calc_momentum(universe_df, close_df, lookback)

    _display_top_metrics(top_df, universe_count=len(universe_df))

    tab1, tab2 = st.tabs(["📊 모멘텀 차트", "🏷️ 테마 그룹"])

    with tab1:
        if top_df is None or top_df.empty:
            st.info("표시할 모멘텀 결과가 없습니다.")
        else:
            fig = plot_momentum_bar(top_df)
            st.plotly_chart(fig, use_container_width=True)

            # --- 섹터/테마별 모멘텀 요약 ---
            st.subheader("📌 섹터·테마별 모멘텀 순위")
            sector_summary = (
                top_df.assign(Sector_KR=top_df["Sector"].map(_tr_sector))
                .groupby("Sector_KR")
                .agg(
                    종목수=("Ticker", "count"),
                    평균수익률=("Return(%)", "mean"),
                    대표종목=("Ticker", "first"),
                )
                .sort_values("평균수익률", ascending=False)
                .reset_index()
                .rename(columns={"Sector_KR": "섹터"})
            )
            sector_summary["평균수익률"] = sector_summary["평균수익률"].map(lambda x: f"{x:.1f}%")

            # 1등 섹터 강조
            best_sector = sector_summary.iloc[0]
            st.success(
                f"🏆 **모멘텀 최강 섹터: {best_sector['섹터']}** "
                f"— 평균 수익률 {best_sector['평균수익률']}, "
                f"Top 30 내 {best_sector['종목수']}개 종목 (대표: {best_sector['대표종목']})"
            )

            sector_summary.index = range(1, len(sector_summary) + 1)
            st.dataframe(sector_summary, use_container_width=True, height=300)

            st.subheader("Top 30 테이블")
            display_df = _safe_table_df(top_df).copy()
            display_df.index = range(1, len(display_df) + 1)
            st.dataframe(
                display_df,
                use_container_width=True,
                height=420,
                column_config={
                    "Return(%)": st.column_config.NumberColumn("수익률(%)", format="%.1f"),
                },
            )

    with tab2:
        if top_df is None or top_df.empty:
            st.info("테마 그룹핑을 위한 Top 30 데이터가 없습니다.")
        else:
            groups = auto_group_themes(top_df)
            st.caption(f"총 {len(groups)}개 테마 그룹 식별")
            render_group_cards(groups)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.warning(f"⚠️ 예기치 못한 오류가 발생했습니다: {e}")