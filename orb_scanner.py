import os
import time
import requests
import yfinance as yf
import pandas as pd
import pytz
from datetime import datetime

# ================= SETTINGS =================
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

STOCK_GROUPS = {
    # --- Pehle wale 3 Index Groups ---
    "NIFTY NEXT 50": [
        "HAL", "BEL", "TRENT", "DLF", "VBL", "PFC", "RECLTD", "IOC", "GAIL", "CHOLAFIN",
        "HAVELLS", "AMBUJACEM", "DABUR", "GODREJCP", "PIDILITIND", "TVSMOTOR", "VEDL",
        "INDIGO", "SIEMENS", "ABB", "BAJAJHLDNG", "ICICIGI", "ICICIPRULI", "NAUKRI",
        "MOTHERSON", "DIVISLAB", "PNB", "BANKBARODA", "CANBK", "JINDALSTEL"
    ],
    "NIFTY MIDCAP 100": [
        "POLYCAB", "COFORGE", "PERSISTENT", "DIXON", "AUROPHARMA", "LUPIN", "CUMMINSIND",
        "BHEL", "SAIL", "NMDC", "ASHOKLEY", "FEDERALBNK", "IDFCFIRSTB", "AUBANK",
        "MPHASIS", "VOLTAS", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD", "MAXHEALTH",
        "FORTIS", "SUPREMEIND", "ASTRAL", "PIIND", "SRF", "TATAELXSI", "KPITTECH",
        "SUZLON", "YESBANK", "IRCTC"
    ],
    "NIFTY SMALLCAP 100": [
        "CDSL", "MCX", "ANGELONE", "IEX", "LAURUSLABS", "NATCOPHARM", "NBCC", "HUDCO",
        "RVNL", "IRCON", "HFCL", "KEC", "RBLBANK", "KARURVYSYA", "REDINGTON",
        "CHAMBLFERT", "GNFC", "TATACHEM", "EXIDEIND", "CROMPTON", "RADICO", "KFINTECH",
        "BSOFT", "CYIENT", "NCC", "MANAPPURAM", "GRANULES", "TRIDENT", "DELHIVERY", "JUBLFOOD"
    ],

    # --- Har Industry (Sector) Groups ---
    "BANKING": [
        "HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK",
        "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB", "FEDERALBNK",
        "IDFCFIRSTB", "AUBANK", "BANDHANBNK"
    ],
    "IT & TECH": [
        "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE",
        "MPHASIS", "TATAELXSI", "KPITTECH", "OFSS", "LTTS", "BSOFT", "CYIENT"
    ],
    "AUTO": [
        "MARUTI", "M&M", "TMPV", "TMCV", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO",
        "TVSMOTOR", "ASHOKLEY", "BHARATFORG", "MOTHERSON", "BALKRISIND", "MRF",
        "APOLLOTYRE", "EXIDEIND"
    ],
    "PHARMA & HEALTHCARE": [
        "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "APOLLOHOSP", "TORNTPHARM",
        "LUPIN", "AUROPHARMA", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS",
        "MAXHEALTH", "FORTIS", "GRANULES"
    ],
    "FMCG": [
        "HINDUNILVR", "ITC", "NESTLEIND", "BRITANNIA", "TATACONSUM", "GODREJCP",
        "DABUR", "MARICO", "COLPAL", "VBL", "UBL", "RADICO", "EMAMILTD", "PATANJALI"
    ],
    "METAL": [
        "TATASTEEL", "HINDALCO", "JSWSTEEL", "VEDL", "JINDALSTEL", "NMDC", "SAIL",
        "NATIONALUM", "HINDZINC", "APLAPOLLO", "JSL", "RATNAMANI"
    ],
    "ENERGY & POWER": [
        "RELIANCE", "ONGC", "NTPC", "POWERGRID", "COALINDIA", "BPCL", "IOC", "GAIL",
        "TATAPOWER", "ADANIPOWER", "ADANIGREEN", "JSWENERGY", "NHPC", "TORNTPOWER", "PETRONET"
    ],
    "REALTY": [
        "DLF", "GODREJPROP", "LODHA", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD",
        "BRIGADE", "SOBHA", "ANANTRAJ"
    ],
    "FIN SERVICES": [
        "BAJFINANCE", "BAJAJFINSV", "JIOFIN", "SHRIRAMFIN", "CHOLAFIN", "SBILIFE",
        "HDFCLIFE", "ICICIGI", "ICICIPRULI", "PFC", "RECLTD", "MUTHOOTFIN",
        "SBICARD", "ANGELONE", "CDSL"
    ],
    "INFRA & DEFENCE": [
        "LT", "HAL", "BEL", "MAZDOCK", "COCHINSHIP", "BDL", "BHEL", "SIEMENS",
        "ABB", "CUMMINSIND", "POLYCAB", "CGPOWER", "RVNL", "NBCC", "IRCON"
    ],
    "CHEMICALS": [
        "PIDILITIND", "SRF", "PIIND", "UPL", "DEEPAKNTR", "NAVINFLUOR", "AARTIIND",
        "TATACHEM", "FLUOROCHEM", "ATUL", "CLEAN", "CHAMBLFERT"
    ],
    "TELECOM, MEDIA & CONSUMER": [
        "BHARTIARTL", "INDUSTOWER", "IDEA", "TITAN", "TRENT", "ASIANPAINT",
        "ETERNAL", "DMART", "INDIGO", "DIXON", "HAVELLS", "VOLTAS", "SUNTV",
        "ZEEL", "PVRINOX"
    ]
}

TOP_N = 3                   # Har group aur industry se Top 3 Gainers & Top 3 Losers
GAP_WARNING_PCT = 1.50      # 1.5% se zyada gap par warning
MAX_CANDLE_PCT = 1.50       # First 15m ORB candle <= 1.5%
MIN_BODY_RATIO = 0.30       # Breakout candle mein kam se kam 30% solid body ho
BREAKOUT_BUFFER_PCT = 0.05  # ORB High/Low ke 0.05% clear bahar closing zaroori
CHECK_INTERVAL = 60         # Har 60 sec mein closed 15m candle check
MARKET_END_TIME = "11:32"   # 11:15-11:30 wali aakhri candle check karke stop
MAX_RUNTIME_MINS = 165
IST = pytz.timezone("Asia/Kolkata")
# ============================================


def send_telegram(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)
    except Exception as e:
        print("Telegram Error:", e)


def to_ist(df):
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC").tz_convert(IST)
    else:
        df.index = df.index.tz_convert(IST)
    return df


def get_dates(df):
    if df.index.tz is None:
        return df.index.date
    return df.index.tz_convert(IST).date


def extract_ticker_df(batch_df, ticker):
    if batch_df is None or batch_df.empty:
        return pd.DataFrame()
    if isinstance(batch_df.columns, pd.MultiIndex):
        if ticker in batch_df.columns.get_level_values(0):
            sub = batch_df[ticker].copy()
        elif ticker in batch_df.columns.get_level_values(1):
            sub = batch_df.xs(ticker, axis=1, level=1).copy()
        else:
            return pd.DataFrame()
    else:
        sub = batch_df.copy()

    required = ["Open", "High", "Low", "Close"]
    if not all(col in sub.columns for col in required):
        return pd.DataFrame()
    return sub.dropna(subset=required)


def download_in_chunks(tickers, period, interval, chunk_size=50):
    data_map = {}
    unique_tickers = list(dict.fromkeys(tickers))
    for i in range(0, len(unique_tickers), chunk_size):
        chunk = unique_tickers[i:i + chunk_size]
        batch = None
        for _ in range(3):
            try:
                batch = yf.download(
                    chunk,
                    period=period,
                    interval=interval,
                    auto_adjust=False,
                    group_by="ticker",
                    threads=True,
                    progress=False
                )
                if batch is not None and not batch.empty:
                    break
            except Exception as e:
                print("Chunk download error:", e)
            time.sleep(4)

        if batch is None or batch.empty:
            continue

        for t in chunk:
            sub = extract_ticker_df(batch, t)
            if not sub.empty:
                data_map[t] = sub
    return data_map


def build_orb_watchlist():
    all_symbols = list(dict.fromkeys(s for syms in STOCK_GROUPS.values() for s in syms))
    tickers = [f"{s}.NS" for s in all_symbols]
    today = datetime.now(IST).date()

    # Exact NSE Open/Prev Close + full 9:15-9:30 wicks ke liye 1d, 1m aur 15m merge
    d1_map = download_in_chunks(tickers, period="5d", interval="1d", chunk_size=50)
    m1_map = download_in_chunks(tickers, period="1d", interval="1m", chunk_size=50)
    m15_map = download_in_chunks(tickers, period="1d", interval="15m", chunk_size=50)

    if not m1_map and not m15_map:
        return {}, 0

    symbol_stats = {}
    today_found = 0

    for sym in all_symbols:
        ticker = f"{sym}.NS"
        d1 = d1_map.get(ticker)
        m1 = m1_map.get(ticker)
        m15 = m15_map.get(ticker)

        if d1 is None or d1.empty:
            continue

        d1 = d1.sort_index()
        d1_dates = get_dates(d1)
        prev_d1 = d1[d1_dates < today]
        today_d1 = d1[d1_dates == today]
        if prev_d1.empty:
            continue

        prev_close = float(prev_d1.iloc[-1]["Close"])
        official_open = float(today_d1.iloc[-1]["Open"]) if not today_d1.empty else None

        m1_orb = pd.DataFrame()
        if m1 is not None and not m1.empty:
            m1 = to_ist(m1).sort_index()
            m1_today = m1[m1.index.date == today]
            if not m1_today.empty:
                m1_times = m1_today.index.strftime("%H:%M")
                m1_orb = m1_today[(m1_times >= "09:15") & (m1_times < "09:30")]

        m15_orb = pd.DataFrame()
        if m15 is not None and not m15.empty:
            m15 = to_ist(m15).sort_index()
            m15_today = m15[m15.index.date == today]
            if not m15_today.empty:
                m15_orb = m15_today[m15_today.index.strftime("%H:%M") == "09:15"]

        if m1_orb.empty and m15_orb.empty:
            continue

        today_found += 1

        highs = []
        lows = []
        if not m1_orb.empty:
            highs.append(float(m1_orb["High"].max()))
            lows.append(float(m1_orb["Low"].min()))
        if not m15_orb.empty:
            highs.append(float(m15_orb["High"].max()))
            lows.append(float(m15_orb["Low"].min()))

        if official_open and official_open > 0:
            orb_open = official_open
            highs.append(official_open)
            lows.append(official_open)
        elif not m1_orb.empty:
            orb_open = float(m1_orb.iloc[0]["Open"])
        else:
            orb_open = float(m15_orb.iloc[0]["Open"])

        orb_high = max(highs)
        orb_low = min(lows)
        orb_close = float(m1_orb.iloc[-1]["Close"]) if not m1_orb.empty else float(m15_orb.iloc[0]["Close"])

        orb_range = orb_high - orb_low
        if orb_open <= 0 or prev_close <= 0 or orb_range <= 0:
            continue

        pchange = ((orb_close - prev_close) / prev_close) * 100
        gap_pct = ((orb_open - prev_close) / prev_close) * 100
        candle_pct = (orb_range / orb_open) * 100
        one_third = orb_range / 3.0

        symbol_stats[sym] = {
            "symbol": sym,
            "pchange": pchange,
            "high": orb_high,
            "low": orb_low,
            "upper_third": orb_high - one_third,
            "lower_third": orb_low + one_third,
            "gap_pct": gap_pct,
            "candle_pct": candle_pct,
            "valid": candle_pct <= MAX_CANDLE_PCT,
            "alerted": False
        }

    orb_map = {}
    for group_name, symbols in STOCK_GROUPS.items():
        items = [symbol_stats[s] for s in symbols if s in symbol_stats]
        if not items:
            continue

        items.sort(key=lambda x: x["pchange"], reverse=True)
        selected = [(x, f"{group_name} (Top Gainer {x['pchange']:+.2f}%)") for x in items[:TOP_N]]
        selected += [(x, f"{group_name} (Top Loser {x['pchange']:+.2f}%)") for x in items[-TOP_N:]]

        for item, tag in selected:
            sym = item["symbol"]
            if item["valid"]:
                if sym in orb_map:
                    if tag not in orb_map[sym]["tags"]:
                        orb_map[sym]["tags"].append(tag)
                else:
                    entry = dict(item)
                    entry["tags"] = [tag]
                    orb_map[sym] = entry

    return orb_map, today_found


def check_15m_orb_breakout(today_5m, info, now_ist):
    if today_5m is None or today_5m.empty:
        return None

    today_5m = to_ist(today_5m).sort_index()
    today_5m = today_5m[~today_5m.index.duplicated(keep="last")]
    today_5m = today_5m[today_5m.index.date == now_ist.date()]
    if today_5m.empty:
        return None

    df_15m = today_5m.resample("15min").agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last"
    })
    df_15m["bar_count"] = today_5m["Close"].resample("15min").count()
    df_15m = df_15m.dropna(subset=["Open", "High", "Low", "Close"])

    # Sirf poori tarah closed post-ORB 15m candles (teeno 5m bars complete hon)
    post_orb = df_15m[
        (df_15m.index.strftime("%H:%M") >= "09:30")
        & (df_15m.index + pd.Timedelta(minutes=16) <= now_ist)
        & (df_15m["bar_count"] == 3)
    ]
    if post_orb.empty:
        return None

    latest = post_orb.iloc[-1]
    o = float(latest["Open"])
    h = float(latest["High"])
    l = float(latest["Low"])
    c = float(latest["Close"])

    c_range = h - l
    if c_range <= 0:
        return None

    body_ratio = abs(c - o) / c_range
    if body_ratio < MIN_BODY_RATIO:
        return None

    candle_start = latest.name
    candle_end = candle_start + pd.Timedelta(minutes=15)
    candle_time = f"{candle_start.strftime('%H:%M')}-{candle_end.strftime('%H:%M')}"

    long_trigger = info["high"] * (1 + BREAKOUT_BUFFER_PCT / 100.0)
    short_trigger = info["low"] * (1 - BREAKOUT_BUFFER_PCT / 100.0)

    # Proper Green Body Close above ORB High
    if c > o and c > long_trigger:
        return {"side": "LONG", "price": c, "candle_time": candle_time}

    # Proper Red Body Close below ORB Low
    if c < o and c < short_trigger:
        return {"side": "SHORT", "price": c, "candle_time": candle_time}

    return None


def main():
    start_ts = time.time()
    print("Cloud ORB Scanner Started...")
    send_telegram("🚀 <b>NSE ORB Scanner Started!</b>\n9:15-9:30 AM exact ORB lock hone ka wait kar raha hai...")

    while datetime.now(IST).strftime("%H:%M") < "09:32":
        time.sleep(15)

    orb_map, today_found = build_orb_watchlist()
    if today_found == 0 and datetime.now(IST).strftime("%H:%M") < "09:36":
        time.sleep(60)
        orb_map, today_found = build_orb_watchlist()

    if today_found == 0:
        send_telegram("📅 Aaj NSE market band hai (ya data abhi available nahi hai). Scanner stop ho raha hai.")
        return

    if not orb_map:
        send_telegram("⚠️ Aaj koi bhi Top Gainer/Loser 1.5% ORB candle filter mein pass nahi hua.")
        return

    valid_list = ", ".join(orb_map.keys())
    send_telegram(
        f"✅ <b>9:15-9:30 AM Exact ORB Locked!</b>\n"
        f"Groups Scanned: {len(STOCK_GROUPS)} (Indices + All Industries)\n"
        f"Valid Stocks ({len(orb_map)}): {valid_list}\n"
        f"⚡ 9:30 AM se 11:30 AM tak proper 15m Body Close breakout aate hi alert milega."
    )

    while datetime.now(IST).strftime("%H:%M") <= MARKET_END_TIME:
        if (time.time() - start_ts) / 60 >= MAX_RUNTIME_MINS:
            break

        active_syms = [s for s, info in orb_map.items() if not info["alerted"]]
        if not active_syms:
            send_telegram("✅ Saare valid stocks ke ORB alerts bhej diye gaye hain. Scanner stopped.")
            return

        tickers = [f"{s}.NS" for s in active_syms]
        now_ist = datetime.now(IST)

        try:
            live_map = download_in_chunks(tickers, period="1d", interval="5m", chunk_size=50)
            for sym in active_syms:
                info = orb_map[sym]
                sig = check_15m_orb_breakout(live_map.get(f"{sym}.NS"), info, now_ist)
                if not sig:
                    continue

                info["alerted"] = True
                category_text = " | ".join(info["tags"])
                gap_warn = (
                    f"\n⚠️ <b>GAP WARNING:</b> {info['gap_pct']:+.2f}%"
                    if abs(info["gap_pct"]) >= GAP_WARNING_PCT
                    else f"\nGap: {info['gap_pct']:+.2f}%"
                )

                if sig["side"] == "LONG":
                    msg = (
                        f"🟢 <b>LONG ORB BREAKOUT: {sym}</b>\n"
                        f"Category: {category_text}\n"
                        f"Breakout Candle: {sig['candle_time']}\n"
                        f"ORB Range: ₹{info['low']:.2f} - ₹{info['high']:.2f}\n"
                        f"Entry (15m Close): ₹{sig['price']:.2f}\n"
                        f"1/3 SL: ₹{info['upper_third']:.2f}\n"
                        f"15m ORB: {info['candle_pct']:.2f}% (Valid)"
                        f"{gap_warn}"
                    )
                else:
                    msg = (
                        f"🔴 <b>SHORT ORB BREAKOUT: {sym}</b>\n"
                        f"Category: {category_text}\n"
                        f"Breakout Candle: {sig['candle_time']}\n"
                        f"ORB Range: ₹{info['low']:.2f} - ₹{info['high']:.2f}\n"
                        f"Entry (15m Close): ₹{sig['price']:.2f}\n"
                        f"1/3 SL: ₹{info['lower_third']:.2f}\n"
                        f"15m ORB: {info['candle_pct']:.2f}% (Valid)"
                        f"{gap_warn}"
                    )

                send_telegram(msg)
                print(msg)
        except Exception as e:
            print("Scan loop error:", e)

        time.sleep(CHECK_INTERVAL)

    send_telegram("🛑 Scan time khatam (11:30 AM). Cloud Scanner stopped.")


if __name__ == "__main__":
    main()
