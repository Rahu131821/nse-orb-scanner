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

# --- STRICT BEST-ORB FILTER SETTINGS ---
TOP_N = 3                # Har group/industry se max Top 3 Gainers & Top 3 Losers
MIN_MOVE_PCT = 0.50      # Flat stocks reject: Gainer >= +0.50%, Loser <= -0.50%
MAX_GAP_PCT = 1.50       # 1.5% se zyada gap wale stocks skip
MIN_CANDLE_PCT = 0.35    # 0.35% se chhoti dead 15m candle skip
MAX_CANDLE_PCT = 1.50    # 1.5% se badi overextended 15m candle skip
MIN_BODY_RATIO = 0.40    # Breakout 15m candle ki body >= 40% honi chahiye
MIN_VOL_MULT = 1.10      # Breakout volume pichli post-ORB candles ke avg se >= 1.1x
LAST_SIGNAL_TIME = "14:30"  # 2:30 PM ke baad naye intraday alerts band
CHECK_INTERVAL = 60      # Har 60 second mein closed 15m candle check
MAX_RUNTIME_MINS = 335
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
    sub = sub.dropna(subset=required)
    if "Volume" not in sub.columns:
        sub["Volume"] = 0
    else:
        sub["Volume"] = sub["Volume"].fillna(0)
    return sub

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

    # 5m data se exact 09:15-09:30 ORB candle banate hain (15m mismatch bug fix)
    data_map = download_in_chunks(tickers, period="5d", interval="5m", chunk_size=50)
    if not data_map:
        return {}, 0

    symbol_stats = {}
    today_found = 0

    for sym in all_symbols:
        sub = data_map.get(f"{sym}.NS")
        if sub is None or sub.empty:
            continue
        sub = to_ist(sub).sort_index()
        today_df = sub[sub.index.date == today]
        prev_df = sub[sub.index.date < today]
        if today_df.empty or prev_df.empty:
            continue

        today_found += 1

        # Exact 09:15, 09:20, 09:25 bars verify karein
        times = today_df.index.strftime("%H:%M")
        orb_bars = today_df[(times >= "09:15") & (times < "09:30")]
        if orb_bars.empty or "09:15" not in set(orb_bars.index.strftime("%H:%M")):
            continue

        prev_close = float(prev_df.iloc[-1]["Close"])
        orb_open = float(orb_bars.iloc[0]["Open"])
        orb_high = float(orb_bars["High"].max())
        orb_low = float(orb_bars["Low"].min())
        orb_close = float(orb_bars.iloc[-1]["Close"])
        orb_vol = float(orb_bars["Volume"].sum())

        orb_range = orb_high - orb_low
        if orb_open <= 0 or prev_close <= 0 or orb_range <= 0:
            continue

        pchange = ((orb_close - prev_close) / prev_close) * 100
        gap_pct = ((orb_open - prev_close) / prev_close) * 100
        candle_pct = (orb_range / orb_open) * 100
        one_third = orb_range / 3.0

        valid_orb = (
            MIN_CANDLE_PCT <= candle_pct <= MAX_CANDLE_PCT
            and abs(gap_pct) < MAX_GAP_PCT
        )

        symbol_stats[sym] = {
            "symbol": sym,
            "pchange": pchange,
            "open": orb_open,
            "close": orb_close,
            "high": orb_high,
            "low": orb_low,
            "range": orb_range,
            "orb_vol": orb_vol,
            "upper_third": orb_high - one_third,
            "lower_third": orb_low + one_third,
            "gap_pct": gap_pct,
            "candle_pct": candle_pct,
            "valid": valid_orb,
            "alerted": False
        }

    orb_map = {}
    for group_name, symbols in STOCK_GROUPS.items():
        items = [symbol_stats[s] for s in symbols if s in symbol_stats]
        if not items:
            continue

        # Sirf strong Top Gainers (green 15m candle + >= 0.50% move) -> LONG only
        gainers = [
            x for x in items
            if x["valid"] and x["pchange"] >= MIN_MOVE_PCT and x["close"] > x["open"]
        ]
        gainers.sort(key=lambda x: x["pchange"], reverse=True)

        # Sirf strong Top Losers (red 15m candle + <= -0.50% move) -> SHORT only
        losers = [
            x for x in items
            if x["valid"] and x["pchange"] <= -MIN_MOVE_PCT and x["close"] < x["open"]
        ]
        losers.sort(key=lambda x: x["pchange"])

        selected = [
            (x, "LONG", f"{group_name} (Top Gainer {x['pchange']:+.2f}%)")
            for x in gainers[:TOP_N]
        ] + [
            (x, "SHORT", f"{group_name} (Top Loser {x['pchange']:+.2f}%)")
            for x in losers[:TOP_N]
        ]

        for item, side, tag in selected:
            sym = item["symbol"]
            if sym in orb_map:
                if tag not in orb_map[sym]["tags"]:
                    orb_map[sym]["tags"].append(tag)
            else:
                entry = dict(item)
                entry["side"] = side
                entry["tags"] = [tag]
                orb_map[sym] = entry

    return orb_map, today_found

def check_confirmed_15m_breakout(today_5m, info, now_ist):
    if today_5m is None or today_5m.empty:
        return None

    today_5m = to_ist(today_5m).sort_index()
    today_date = now_ist.date()
    today_5m = today_5m[today_5m.index.date == today_date]
    if today_5m.empty:
        return None

    # Intraday VWAP calculate karein
    tp = (today_5m["High"] + today_5m["Low"] + today_5m["Close"]) / 3.0
    cum_vol = today_5m["Volume"].cumsum()
    vwap_series = (tp * today_5m["Volume"]).cumsum() / cum_vol.replace(0, pd.NA)

    # Exact 15-minute candles banayein (09:15, 09:30, 09:45, 10:00...)
    df_15m = today_5m.resample("15min", origin="start_day", offset="15min").agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum"
    }).dropna(subset=["Open", "High", "Low", "Close"])

    # Sirf COMPLETED (closed) post-ORB 15m candles (09:30 ke baad)
    post_orb = df_15m[
        (df_15m.index.strftime("%H:%M") >= "09:30")
        & (df_15m.index + pd.Timedelta(minutes=15) <= now_ist)
    ]
    if post_orb.empty:
        return None

    latest = post_orb.iloc[-1]
    candle_start = latest.name
    candle_end = candle_start + pd.Timedelta(minutes=15)

    o = float(latest["Open"])
    h = float(latest["High"])
    l = float(latest["Low"])
    c = float(latest["Close"])
    v = float(latest["Volume"])

    c_range = h - l
    if c_range <= 0:
        return None

    # 1. Strong candle body check (doji/weak wick breakout reject)
    body_ratio = abs(c - o) / c_range
    if body_ratio < MIN_BODY_RATIO:
        return None

    # 2. Volume confirmation
    if len(post_orb) == 1:
        if info["orb_vol"] > 0 and v < 0.25 * info["orb_vol"]:
            return None
    else:
        prior_avg_vol = float(post_orb.iloc[:-1]["Volume"].mean())
        if prior_avg_vol > 0 and v < MIN_VOL_MULT * prior_avg_vol:
            return None

    # 3. VWAP at candle close
    vwap_slice = vwap_series[vwap_series.index < candle_end].dropna()
    if vwap_slice.empty:
        return None
    vwap_val = float(vwap_slice.iloc[-1])

    # 4. Direction-aligned breakout + no overextended chase
    if info["side"] == "LONG":
        if (
            c > info["high"]
            and c > o
            and c > vwap_val
            and (c - info["high"]) <= info["range"]
        ):
            return {
                "side": "LONG",
                "price": c,
                "vwap": vwap_val,
                "candle_time": f"{candle_start.strftime('%H:%M')}-{candle_end.strftime('%H:%M')}"
            }

    elif info["side"] == "SHORT":
        if (
            c < info["low"]
            and c < o
            and c < vwap_val
            and (info["low"] - c) <= info["range"]
        ):
            return {
                "side": "SHORT",
                "price": c,
                "vwap": vwap_val,
                "candle_time": f"{candle_start.strftime('%H:%M')}-{candle_end.strftime('%H:%M')}"
            }

    return None

def main():
    start_ts = time.time()
    print("Refined Cloud ORB Scanner Started...")
    send_telegram("🚀 <b>Refined NSE ORB Scanner Started!</b>\n9:30 AM exact 5m-built ORB lock hone ka wait kar raha hai...")

    while datetime.now(IST).strftime("%H:%M") < "09:32":
        time.sleep(15)

    orb_map, today_found = build_orb_watchlist()
    if today_found == 0:
        send_telegram("📅 Aaj NSE market band hai (ya data abhi available nahi hai). Scanner stop ho raha hai.")
        return

    if not orb_map:
        send_telegram("⚠️ Aaj koi bhi stock strict Best-ORB filter (Move >= 0.5%, Gap < 1.5%, Candle 0.35%-1.5%) mein pass nahi hua.")
        return

    long_syms = [s for s, d in orb_map.items() if d["side"] == "LONG"]
    short_syms = [s for s, d in orb_map.items() if d["side"] == "SHORT"]

    send_telegram(
        f"✅ <b>9:30 AM Best-ORB Watchlist Locked!</b>\n"
        f"Groups Scanned: {len(STOCK_GROUPS)} (Indices + All Industries)\n"
        f"🟢 <b>LONG Watch ({len(long_syms)}):</b> {', '.join(long_syms) if long_syms else 'None'}\n"
        f"🔴 <b>SHORT Watch ({len(short_syms)}):</b> {', '.join(short_syms) if short_syms else 'None'}\n"
        f"⚡ Confirmed 15m Close + VWAP + Volume monitoring active (till {LAST_SIGNAL_TIME})."
    )

    while datetime.now(IST).strftime("%H:%M") <= LAST_SIGNAL_TIME:
        if (time.time() - start_ts) / 60 >= MAX_RUNTIME_MINS:
            break

        active_syms = [s for s, info in orb_map.items() if not info["alerted"]]
        if not active_syms:
            send_telegram("✅ Watchlist ke saare high-quality setups trigger ho chuke hain. Scanner stopped.")
            return

        tickers = [f"{s}.NS" for s in active_syms]
        now_ist = datetime.now(IST)

        try:
            live_map = download_in_chunks(tickers, period="1d", interval="5m", chunk_size=50)
            for sym in active_syms:
                info = orb_map[sym]
                sig = check_confirmed_15m_breakout(live_map.get(f"{sym}.NS"), info, now_ist)
                if not sig:
                    continue

                info["alerted"] = True
                category_text = " | ".join(info["tags"])

                if sig["side"] == "LONG":
                    msg = (
                        f"🟢 <b>BEST LONG ORB: {sym}</b>\n"
                        f"Category: {category_text}\n"
                        f"15m Breakout Candle: {sig['candle_time']}\n"
                        f"ORB Range: ₹{info['low']:.2f} - ₹{info['high']:.2f}\n"
                        f"Entry (15m Close): ₹{sig['price']:.2f}\n"
                        f"1/3 SL: ₹{info['upper_third']:.2f}\n"
                        f"VWAP: ₹{sig['vwap']:.2f} (Above ✅)\n"
                        f"15m ORB: {info['candle_pct']:.2f}% | Gap: {info['gap_pct']:+.2f}%"
                    )
                else:
                    msg = (
                        f"🔴 <b>BEST SHORT ORB: {sym}</b>\n"
                        f"Category: {category_text}\n"
                        f"15m Breakout Candle: {sig['candle_time']}\n"
                        f"ORB Range: ₹{info['low']:.2f} - ₹{info['high']:.2f}\n"
                        f"Entry (15m Close): ₹{sig['price']:.2f}\n"
                        f"1/3 SL: ₹{info['lower_third']:.2f}\n"
                        f"VWAP: ₹{sig['vwap']:.2f} (Below ✅)\n"
                        f"15m ORB: {info['candle_pct']:.2f}% | Gap: {info['gap_pct']:+.2f}%"
                    )

                send_telegram(msg)
                print(msg)
        except Exception as e:
            print("Scan loop error:", e)

        time.sleep(CHECK_INTERVAL)

    send_telegram("🛑 Intraday ORB window close (2:30 PM). Cloud Scanner stopped.")

if __name__ == "__main__":
    main()
