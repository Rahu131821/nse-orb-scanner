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
    ]
}

TOP_N = 3                # Har category se Top 3 Gainers aur Top 3 Losers
GAP_WARNING_PCT = 1.5    # 1.5% se zyada gap par warning
MAX_CANDLE_PCT = 1.5     # 1.5% se badi 15m candle par NO TRADE
CHECK_INTERVAL = 60      # Har 60 second mein fast breakout check
MAX_RUNTIME_MINS = 335   # GitHub 6-hour limit se pehle safe exit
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
        if ticker not in batch_df.columns.get_level_values(0):
            return pd.DataFrame()
        sub = batch_df[ticker].copy()
    else:
        sub = batch_df.copy()
    return sub.dropna(subset=["Open", "High", "Low", "Close"])

def build_orb_watchlist():
    all_symbols = [s for syms in STOCK_GROUPS.values() for s in syms]
    tickers = [f"{s}.NS" for s in all_symbols]
    today = datetime.now(IST).date()

    batch = None
    for attempt in range(5):
        batch = yf.download(tickers, period="5d", interval="15m", group_by="ticker", threads=True, progress=False)
        if batch is not None and not batch.empty:
            break
        time.sleep(15)

    if batch is None or batch.empty:
        return {}, 0

    group_metrics = {g: [] for g in STOCK_GROUPS}
    today_found = 0

    for group_name, symbols in STOCK_GROUPS.items():
        for sym in symbols:
            sub = extract_ticker_df(batch, f"{sym}.NS")
            if sub.empty:
                continue
            sub = to_ist(sub)
            today_df = sub[sub.index.date == today]
            prev_df = sub[sub.index.date < today]
            if today_df.empty or prev_df.empty:
                continue

            today_found += 1
            first_candle = today_df.iloc[0]
            prev_close = float(prev_df.iloc[-1]["Close"])

            orb_open = float(first_candle["Open"])
            orb_high = float(first_candle["High"])
            orb_low = float(first_candle["Low"])
            orb_close = float(first_candle["Close"])

            pchange = ((orb_close - prev_close) / prev_close) * 100
            gap_pct = ((orb_open - prev_close) / prev_close) * 100
            orb_range = orb_high - orb_low
            candle_pct = (orb_range / orb_open) * 100 if orb_open else 999
            one_third = orb_range / 3.0

            group_metrics[group_name].append({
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
            })

    orb_map = {}
    for group_name, items in group_metrics.items():
        if not items:
            continue
        items.sort(key=lambda x: x["pchange"], reverse=True)
        selected = [(x, f"{group_name} (Top Gainer {x['pchange']:+.2f}%)") for x in items[:TOP_N]]
        selected += [(x, f"{group_name} (Top Loser {x['pchange']:+.2f}%)") for x in items[-TOP_N:]]

        for item, tag in selected:
            sym = item["symbol"]
            if item["valid"]:
                item["tag"] = tag
                orb_map[sym] = item
            else:
                print(f"Skipped {sym}: 15m candle {item['candle_pct']:.2f}% (> {MAX_CANDLE_PCT}%)")

    return orb_map, today_found

def main():
    start_ts = time.time()
    print("Cloud ORB Scanner Started...")
    send_telegram("🚀 <b>Cloud NSE ORB Scanner Started!</b>\n9:30 AM candle lock hone ka wait kar raha hai...")

    while datetime.now(IST).strftime("%H:%M") < "09:31":
        time.sleep(15)

    orb_map, today_found = build_orb_watchlist()
    if today_found == 0:
        send_telegram("📅 Aaj NSE market band hai (ya data abhi available nahi hai). Scanner stop ho raha hai.")
        return

    if not orb_map:
        send_telegram("⚠️ Aaj koi bhi Top Gainer/Loser 1.5% ORB candle filter mein pass nahi hua.")
        return

    valid_list = ", ".join(orb_map.keys())
    send_telegram(
        f"✅ <b>9:30 AM ORB Locked!</b>\n"
        f"Valid Stocks ({len(orb_map)}): {valid_list}\n"
        f"⚡ Har 60 sec mein breakout monitoring shuru ho gayi hai."
    )

    while datetime.now(IST).strftime("%H:%M") <= "15:10":
        if (time.time() - start_ts) / 60 >= MAX_RUNTIME_MINS:
            break

        active_syms = [s for s, info in orb_map.items() if not info["alerted"]]
        if not active_syms:
            send_telegram("✅ Saare shortlisted stocks ke alerts bhej diye gaye hain. Scanner stopped.")
            return

        tickers = [f"{s}.NS" for s in active_syms]
        try:
            live_batch = yf.download(tickers, period="1d", interval="1m", group_by="ticker", threads=True, progress=False)
            for sym in active_syms:
                info = orb_map[sym]
                sub = extract_ticker_df(live_batch, f"{sym}.NS")
                if sub.empty:
                    continue

                last_close = float(sub.iloc[-1]["Close"])
                gap_warn = (
                    f"\n⚠️ <b>GAP WARNING:</b> {info['gap_pct']:+.2f}%"
                    if abs(info["gap_pct"]) >= GAP_WARNING_PCT
                    else f"\nGap: {info['gap_pct']:+.2f}%"
                )

                if last_close > info["high"]:
                    info["alerted"] = True
                    msg = (
                        f"🟢 <b>LONG SIGNAL: {sym}</b>\n"
                        f"Category: {info['tag']}\n"
                        f"Entry: ₹{last_close:.2f}\n"
                        f"1/3 SL: ₹{info['upper_third']:.2f}\n"
                        f"15m Candle: {info['candle_pct']:.2f}% (Valid)"
                        f"{gap_warn}"
                    )
                    send_telegram(msg)
                    print(msg)

                elif last_close < info["low"]:
                    info["alerted"] = True
                    msg = (
                        f"🔴 <b>SHORT SIGNAL: {sym}</b>\n"
                        f"Category: {info['tag']}\n"
                        f"Entry: ₹{last_close:.2f}\n"
                        f"1/3 SL: ₹{info['lower_third']:.2f}\n"
                        f"15m Candle: {info['candle_pct']:.2f}% (Valid)"
                        f"{gap_warn}"
                    )
                    send_telegram(msg)
                    print(msg)
        except Exception as e:
            print("Scan loop error:", e)

        time.sleep(CHECK_INTERVAL)

    send_telegram("🛑 Market closing time (3:10 PM). Cloud Scanner stopped.")

if __name__ == "__main__":
    main()
