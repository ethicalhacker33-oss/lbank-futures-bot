#!/usr/bin/env python3
import requests
import time
import hashlib
import hmac
import json
import sys
from datetime import datetime

# ============================================================
# API Keys
# ============================================================
API_KEY = "YOUR_API_KEY_HERE"
SECRET_KEY = "YOUR_SECRET_KEY_HERE"

# ============================================================
# Settings - LBank Futures
# ============================================================
BASE_URL = "https://lbkperp.lbank.com"
SYMBOLS = ["FARTCOINUSDT", "PEPEUSDT", "FETUSDT"]
LEVERAGE = 2
AMOUNT = 10
INTERVAL = 180
THRESHOLD = 0.5

# ============================================================
# Helper Functions
# ============================================================
def log_message(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {msg}")

def generate_signature(params, secret_key):
    """Generate HMAC-SHA256 signature for LBank Futures"""
    sorted_params = sorted(params.items())
    query_string = "&".join([f"{k}={v}" for k, v in sorted_params])
    return hmac.new(
        secret_key.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

# ============================================================
# LBank Futures API Functions
# ============================================================
def get_ticker(symbol):
    """Get futures price"""
    url = f"{BASE_URL}/cfd/openApi/v1/pub/ticker"
    params = {"symbol": symbol}
    try:
        response = requests.get(url, params=params, timeout=10)
        log_message(f"🔍 Ticker status: {response.status_code}")
        log_message(f"🔍 Ticker text: {response.text[:200]}")
        if response.text:
            data = response.json()
            log_message(f"🔍 Ticker data: {data}")
            if data.get("code") == 0:
                return float(data["data"]["last"])
            else:
                log_message(f"❌ Ticker error: {data}")
                return None
        else:
            log_message("❌ Ticker: Empty response")
            return None
    except Exception as e:
        log_message(f"❌ Ticker error: {e}")
        return None

def get_account_info():
    """Get futures account information"""
    url = f"{BASE_URL}/cfd/openApi/v1/private/account"
    timestamp = int(time.time() * 1000)
    echostr = hashlib.md5(f"{timestamp}{API_KEY}".encode()).hexdigest()[:40]
    
    params = {
        "api_key": API_KEY,
        "timestamp": timestamp,
        "echostr": echostr,
        "signature_method": "HmacSHA256"
    }
    params["sign"] = generate_signature(params, SECRET_KEY)
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "timestamp": str(timestamp),
        "echostr": echostr,
        "signature_method": "HmacSHA256"
    }
    
    try:
        response = requests.post(url, data=params, headers=headers, timeout=10)
        log_message(f"🔍 Account status: {response.status_code}")
        log_message(f"🔍 Account text: {response.text[:200]}")
        if response.text:
            data = response.json()
            log_message(f"🔍 Account data: {data}")
            return data
        else:
            log_message("❌ Account: Empty response")
            return None
    except Exception as e:
        log_message(f"❌ Account error: {e}")
        return None

def create_order(symbol, side, amount, leverage=LEVERAGE):
    """Place futures order"""
    url = f"{BASE_URL}/cfd/openApi/v1/private/order"
    timestamp = int(time.time() * 1000)
    echostr = hashlib.md5(f"{timestamp}{API_KEY}".encode()).hexdigest()[:40]
    
    params = {
        "api_key": API_KEY,
        "symbol": symbol,
        "side": side,
        "type": "market",
        "amount": str(amount),
        "leverage": str(leverage),
        "timestamp": timestamp,
        "echostr": echostr,
        "signature_method": "HmacSHA256"
    }
    params["sign"] = generate_signature(params, SECRET_KEY)
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "timestamp": str(timestamp),
        "echostr": echostr,
        "signature_method": "HmacSHA256"
    }
    
    try:
        response = requests.post(url, data=params, headers=headers, timeout=10)
        log_message(f"🔍 Order status: {response.status_code}")
        log_message(f"🔍 Order text: {response.text[:200]}")
        if response.text:
            data = response.json()
            log_message(f"🔍 Order data: {data}")
            if data.get("code") == 0:
                return data
            else:
                log_message(f"❌ Order error: {data}")
                return None
        else:
            log_message("❌ Order: Empty response")
            return None
    except Exception as e:
        log_message(f"❌ Order error: {e}")
        return None

# ============================================================
# Strategy
# ============================================================
def get_signal(current_price, previous_price, threshold=THRESHOLD):
    if previous_price is None:
        return "hold"
    change = (current_price - previous_price) / previous_price * 100
    if change <= -threshold:
        return "buy"
    elif change >= threshold:
        return "sell"
    else:
        return "hold"

# ============================================================
# Main Bot
# ============================================================
def run_bot():
    log_message("=" * 60)
    log_message("🚀 LBank Futures Bot (HMAC + echostr)")
    log_message("=" * 60)
    log_message(f"📊 Symbols: {', '.join(SYMBOLS)}")
    log_message(f"📈 Leverage: {LEVERAGE}x")
    log_message(f"💰 Amount: {AMOUNT} USDT")
    log_message("=" * 60)

    # Test account
    log_message("📊 Testing account...")
    account = get_account_info()
    if account and account.get("code") == 0:
        log_message("✅ Account accessible")
    else:
        log_message("⚠️ Account not accessible (check API permissions)")

    previous_prices = {symbol: None for symbol in SYMBOLS}

    while True:
        try:
            for symbol in SYMBOLS:
                log_message(f"\n📊 Checking {symbol}...")
                current_price = get_ticker(symbol)
                if current_price is None:
                    continue

                log_message(f"📊 Price: ${current_price:.4f}")
                signal = get_signal(current_price, previous_prices[symbol])

                if signal == "buy":
                    log_message(f"📈 BUY {symbol}!")
                    create_order(symbol, "buy", AMOUNT)
                elif signal == "sell":
                    log_message(f"📉 SELL {symbol}!")
                    create_order(symbol, "sell", AMOUNT)
                else:
                    if previous_prices[symbol] is not None:
                        change = (current_price - previous_prices[symbol]) / previous_prices[symbol] * 100
                        log_message(f"⚖️ No action. Change: {change:.2f}%")
                    else:
                        log_message(f"⚖️ First check")

                previous_prices[symbol] = current_price

            log_message(f"\n⏳ Waiting {INTERVAL}s...")
            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            log_message("\n🛑 Stopped")
            break
        except Exception as e:
            log_message(f"❌ Error: {e}")
            time.sleep(60)

if __name__ == "__main__":
    run_bot()
