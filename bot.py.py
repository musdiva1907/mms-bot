import requests
import time

# =========================
# AYARLAR
# =========================
TELEGRAM_TOKEN = "TELEGRAM_TOKEN = "8588788362:AAHMDIcU9kenhluBAyEEGJjjHg5iKvpKtx0"
CHAT_ID = "7352684038"

INTERVAL = "15m"  # giriş timeframe
TREND_INTERVAL = "4h"
SETUP_INTERVAL = "1h"

COOLDOWN = 1800  # aynı coin tekrar sinyal süresi (sn)

last_signals = {}

# =========================
# TELEGRAM
# =========================
def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={
        "chat_id": CHAT_ID,
        "text": msg
    })

# =========================
# BINANCE VERİ
# =========================
def get_symbols():
    url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
    data = requests.get(url).json()
    return [s["symbol"] for s in data["symbols"] if s["status"] == "TRADING"]

def get_klines(symbol, interval, limit=100):
    url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
    return requests.get(url).json()

# =========================
# İNDİKATÖR BASİT MANTIK
# =========================
def ema(values, period):
    k = 2 / (period + 1)
    ema_val = values[0]
    for v in values:
        ema_val = v * k + ema_val * (1 - k)
    return ema_val

def get_trend(symbol):
    klines = get_klines(symbol, TREND_INTERVAL)
    closes = [float(k[4]) for k in klines]

    ema50 = ema(closes[-50:], 50)
    ema200 = ema(closes[-200:], 200)

    if ema50 > ema200:
        return "LONG"
    elif ema50 < ema200:
        return "SHORT"
    return "NONE"

def get_setup(symbol):
    klines = get_klines(symbol, SETUP_INTERVAL)
    closes = [float(k[4]) for k in klines]

    ema20 = ema(closes[-20:], 20)
    ema50 = ema(closes[-50:], 50)

    return ema20 > ema50

def get_entry(symbol):
    klines = get_klines(symbol, INTERVAL)
    closes = [float(k[4]) for k in klines]

    ema9 = ema(closes[-9:], 9)
    ema21 = ema(closes[-21:], 21)

    if ema9 > ema21:
        return "LONG"
    elif ema9 < ema21:
        return "SHORT"
    return None

# =========================
# ANA LOOP
# =========================
def run():
    symbols = get_symbols()

    while True:
        try:
            for symbol in symbols:

                trend = get_trend(symbol)
                if trend == "NONE":
                    continue

                setup = get_setup(symbol)
                if not setup:
                    continue

                entry = get_entry(symbol)
                if entry != trend:
                    continue

                key = f"{symbol}_{entry}"
                now = time.time()

                if key in last_signals and now - last_signals[key] < COOLDOWN:
                    continue

                last_signals[key] = now

                msg = f"""
🚨 MMS Sinyal

Coin: {symbol}
Yön: {entry}

4H Trend: {trend}
1H Setup: ONAY
15M Entry: {entry}
"""

                send_telegram(msg)

                print("Sinyal:", symbol, entry)

            time.sleep(60)

        except Exception as e:
            print("Hata:", e)
            time.sleep(10)

# =========================
run()
