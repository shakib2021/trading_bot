import time
import threading
import requests
import json
import os
from datetime import datetime

from core.market_data import MarketData
from core.analysis_engine import AnalysisEngine
from tg_bot.telegram_logger import TelegramLogger

market = MarketData()
analyzer = AnalysisEngine()
telegram = TelegramLogger()

# File to store last processed update ID
LAST_UPDATE_FILE = "last_update_id.json"


def load_last_update_id():
    """Load last processed update ID from file"""
    try:
        if os.path.exists(LAST_UPDATE_FILE):
            with open(LAST_UPDATE_FILE, 'r') as f:
                data = json.load(f)
                return data.get('last_update_id')
    except Exception as e:
        print(f"[LOAD] Error loading: {e}")
    return None


def save_last_update_id(update_id):
    """Save last processed update ID to file"""
    try:
        with open(LAST_UPDATE_FILE, 'w') as f:
            json.dump({'last_update_id': update_id}, f)
    except Exception as e:
        print(f"[SAVE] Error saving: {e}")


def clear_all_pending_updates():
    """Clear all pending updates from Telegram queue"""
    try:
        url = f"https://api.telegram.org/bot{telegram.token}/getUpdates"
        
        # Get all pending updates
        response = requests.get(url, timeout=10).json()
        
        if response.get('result'):
            # Get the highest update_id
            last_id = response['result'][-1]['update_id']
            
            # Tell Telegram to mark all as read (offset = last_id + 1)
            clear_url = f"{url}?offset={last_id + 1}"
            requests.get(clear_url, timeout=10)
            
            print(f"✅ Cleared {len(response['result'])} pending messages from queue")
            return last_id + 1
        else:
            print("✅ No pending messages to clear")
            return None
            
    except Exception as e:
        print(f"[WARNING] Could not clear pending: {e}")
        return None


def safe_delete_message(chat_id, message_id, delay=40):
    """Safe message deletion with error handling"""
    def _delete():
        try:
            time.sleep(delay)
            telegram.delete_message(chat_id, message_id)
            print(f"🗑️ Deleted {message_id}")
        except Exception as e:
            print(f"[DELETE] {e}")
    
    threading.Thread(target=_delete, daemon=True).start()


def analyze_with_timeout(symbol, timeframe, timeout=20):
    """Run analysis with timeout protection"""
    result = [None]
    
    def _analyze():
        try:
            result[0] = analyze(symbol, timeframe)
        except Exception as e:
            print(f"[THREAD] {e}")
            result[0] = None
    
    thread = threading.Thread(target=_analyze, daemon=True)
    thread.start()
    thread.join(timeout=timeout)
    
    if thread.is_alive():
        print(f"[TIMEOUT] {symbol} analysis >{timeout}s")
        return None
    
    return result[0]


def analyze(symbol, timeframe):
    """Multi-timeframe analysis with Fibonacci and SL/TP"""
    try:
        print(f"\n[ANALYZE] {symbol} {timeframe}")
        
        # Get ticker
        ticker = market.get_ticker(symbol, retry=2)
        if not ticker:
            print(f"[ANALYZE] No ticker for {symbol}")
            return None
        
        price = ticker['last']
        print(f"[ANALYZE] Price: ${price:.4f}")
        
        # Get OHLCV data
        ohlcv, ohlcv_higher = market.get_multi_timeframe_data(symbol, timeframe)
        
        if not ohlcv or len(ohlcv) < 20:
            print(f"[ANALYZE] Insufficient data: {len(ohlcv) if ohlcv else 0} candles")
            return None
        
        # Generate signal with SL/TP
        signal, confidence, reasons, sl, tp1, tp2, tp3 = analyzer.generate_signal(
            price, ohlcv, ohlcv_higher, symbol
        )
        
        # Get levels for display
        lows = [c[3] for c in ohlcv[-20:]]
        highs = [c[2] for c in ohlcv[-20:]]
        support = min(lows) if lows else price * 0.95
        resistance = max(highs) if highs else price * 1.05
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "price": price,
            "support": support,
            "resistance": resistance,
            "signal": signal,
            "confidence": confidence,
            "reasons": reasons,
            "sl": sl,
            "tp1": tp1,
            "tp2": tp2,
            "tp3": tp3,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        
    except Exception as e:
        print(f"[ANALYZE ERROR] {e}")
        import traceback
        traceback.print_exc()
        return None


def listen_for_commands():
    # Load last processed update ID from file
    last_update_id = load_last_update_id()
    last_heartbeat = time.time()
    error_count = 0
    
    print("🤖 Bot Started")
    print("📡 Supported: 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w")
    print("💬 Commands: /coin BTC 1h, /help\n")
    
    # 🔥 CRITICAL: Clear ALL pending updates on first start
    if last_update_id is None:
        print("🔄 First time running - clearing all pending messages...")
        cleared_id = clear_all_pending_updates()
        if cleared_id:
            last_update_id = cleared_id
            save_last_update_id(last_update_id)
            print(f"✅ Set starting update ID to {last_update_id}")
    else:
        print(f"📌 Resuming from last update ID: {last_update_id}")
        # Tell Telegram to skip all messages up to last_update_id
        try:
            url = f"https://api.telegram.org/bot{telegram.token}/getUpdates"
            offset_url = f"{url}?offset={last_update_id}"
            requests.get(offset_url, timeout=10)
            print(f"✅ Skipped messages up to ID {last_update_id}")
        except Exception as e:
            print(f"[WARNING] Could not set offset: {e}")
    
    while True:
        try:
            # Heartbeat
            if time.time() - last_heartbeat > 30:
                print(f"💓 Alive at {datetime.now().strftime('%H:%M:%S')}")
                last_heartbeat = time.time()
            
            # 🔥 IMPORTANT: Use offset to only get NEW messages after last_update_id
            url = f"https://api.telegram.org/bot{telegram.token}/getUpdates"
            if last_update_id:
                url += f"?offset={last_update_id + 1}"
            
            response = requests.get(url, timeout=15).json()
            
            error_count = 0
            
            if not response.get('result'):
                time.sleep(1)
                continue
            
            for update in response['result']:
                update_id = update['update_id']
                
                # Skip if we've already processed this
                if last_update_id and update_id <= last_update_id:
                    continue
                
                # Update and save to file
                last_update_id = update_id
                save_last_update_id(last_update_id)
                
                message = update.get('message', {})
                text = message.get('text', '')
                chat_id = message.get('chat', {}).get('id')
                
                if not chat_id:
                    continue
                
                # /coin command
                if text.startswith('/coin'):
                    parts = text.split()
                    
                    if len(parts) < 2:
                        msg_id = telegram.send_message(
                            "❌ Usage: /coin SYMBOL TIMEFRAME\nExample: /coin BTC 1h",
                            chat_id=chat_id
                        )
                        if msg_id:
                            safe_delete_message(chat_id, msg_id, 30)
                        continue
                    
                    coin = parts[1].upper()
                    timeframe = parts[2].lower() if len(parts) > 2 else '1h'
                    
                    # Validate timeframe
                    valid = ['1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w']
                    if timeframe not in valid:
                        msg_id = telegram.send_message(
                            f"❌ Invalid timeframe. Use: {', '.join(valid)}",
                            chat_id=chat_id
                        )
                        if msg_id:
                            safe_delete_message(chat_id, msg_id, 30)
                        continue
                    
                    symbol = f"{coin}/USDT"
                    
                    # Send status
                    status_id = telegram.send_message(
                        f"⏳ Analyzing {symbol} ({timeframe})...",
                        chat_id=chat_id
                    )
                    if status_id:
                        safe_delete_message(chat_id, status_id, 25)
                    
                    # Run analysis
                    result = analyze_with_timeout(symbol, timeframe, timeout=20)
                    
                    if not result:
                        msg_id = telegram.send_message(
                            f"❌ Failed to analyze {coin}\nCheck if pair exists or try again later.",
                            chat_id=chat_id
                        )
                        if msg_id:
                            safe_delete_message(chat_id, msg_id, 40)
                        continue
                    
                    if result['signal'] == 'NEUTRAL':
                        msg_id = telegram.send_message(
                            f"⚪ NEUTRAL for {coin}\n{result['reasons'][0] if result['reasons'] else 'No clear signal'}\n\nTry different timeframe or coin",
                            chat_id=chat_id
                        )
                        if msg_id:
                            safe_delete_message(chat_id, msg_id, 40)
                        continue
                    
                    # Format response
                    emoji = {
                        "STRONG BUY": "🟢🟢",
                        "BUY": "🟢",
                        "STRONG SELL": "🔴🔴",
                        "SELL": "🔴"
                    }.get(result['signal'], "⚪")
                    
                    reasons_text = "\n".join([f"  • {r}" for r in result['reasons'][:5]])
                    
                    # Calculate risk/reward ratio
                    rr_text = ""
                    if result['sl'] and result['tp1']:
                        try:
                            if result['signal'] in ["BUY", "STRONG BUY"]:
                                risk = abs(result['price'] - result['sl'])
                                reward = abs(result['tp1'] - result['price'])
                                if risk > 0:
                                    rr_ratio = reward / risk
                                    rr_text = f"\n \n Risk/Reward: 1:{rr_ratio:.2f}"
                            elif result['signal'] in ["SELL", "STRONG SELL"]:
                                risk = abs(result['sl'] - result['price'])
                                reward = abs(result['price'] - result['tp1'])
                                if risk > 0:
                                    rr_ratio = reward / risk
                                    rr_text = f"\n📊 Risk/Reward: 1:{rr_ratio:.2f}"
                        except:
                            pass
                    
                    # Format SL/TP section
                    sl_tp_text = ""
                    if result['sl'] and result['tp1']:
                        sl_tp_text = f"""


   SL/TP Levels
   ━━━━━━━━━━━━
  🛑 Stop Loss: `${result['sl']:.6f}`
  ✅ TP 1: `${result['tp1']:.6f}`
  ✅ TP 2: `${result['tp2']:.6f}`
  🚀 TP 3: `${result['tp3']:.6f}`{rr_text}"""
                    
                    message_text = f"""
{emoji} {result['signal']} {emoji}
━━━━━━━━━━━━━━━━━━━━━━

🔹 {result['symbol']}| {result['timeframe'].upper()}
💰 Entry: ${result['price']:.6f}

   Key Levels
   ━━━━━━━━━━
   Support: ${result['support']:.6f}
   Resistance: ${result['resistance']:.6f}{sl_tp_text}

   
   Confidence: {result['confidence']}%
   ━━━━━━━━━━

   Analysis
   ━━━━━━━━
{reasons_text}

━━━━━━━━━━━━━━━━━━━━━━
for any advice,contact @sakib_61 || @rektedsam
"""
                    
                    signal_id = telegram.send_message(message_text, chat_id=chat_id)
                    if signal_id:
                        safe_delete_message(chat_id, signal_id, 60)
                    
                    print(f"✅ Sent {result['signal']} for {coin} ({result['confidence']}%)")
                
                # /help command
                elif text.startswith('/help'):
                    help_text = """
🤖 **Crypto Analysis Bot - Professional Trading Signals**

**Commands:**
`/coin SYMBOL TIMEFRAME` - Analyze coin
Example: `/coin BTC 1h`

**Available Timeframes:**
1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w

**Signal Types:**
🟢🟢 **STRONG BUY** - High confidence bullish (4+ confluences)
🟢 **BUY** - Moderate confidence bullish (2-3 confluences)
🔴 **SELL** - Moderate confidence bearish (2-3 confluences)
🔴🔴 **STRONG SELL** - High confidence bearish (4+ confluences)
⚪ **NEUTRAL** - No clear signal / insufficient confluences

**Analysis Features:**
• Multi-timeframe analysis (current + higher TF)
• Fibonacci retracement (for BTC, ETH, major caps)
• Dynamic support/resistance levels
• RSI divergence & oversold/overbought
• MACD momentum confirmation
• EMA alignment (20, 50, 200)
• Volume surge detection
• ATR volatility filter
• Automatic SL/TP levels with RR ratio

**Fibonacci Usage:**
• Activates automatically for: BTC, ETH, BNB, SOL, XRP, ADA, DOGE, MATIC
• Also activates when volume > 1.5x average
• Provides precise entry zones at 0.382, 0.5, 0.618 levels

**Risk Management:**
• Stop Loss: Below 78.6% Fib or swing point
• TP1: 161.8% Fib extension
• TP2: 200% Fib extension
• TP3: 261.8% Fib extension

**Minimum Requirements for Signal:**
• 3+ technical confluences
• Confidence score > 65%
• ATR volatility > 0.3%
• Not in choppy/range-bound market

━━━━━━━━━━━━━━━━━━━━━━
_Always DYOR | Never risk more than 2% per trade_
"""
                    msg_id = telegram.send_message(help_text, chat_id=chat_id)
                    if msg_id:
                        safe_delete_message(chat_id, msg_id, 90)
                
                # /status command
                elif text.startswith('/status'):
                    status_text = f"""
📊 **Bot Status**
━━━━━━━━━━━━━━━━━━━━━━

✅ **Bot is running normally**
🕐 **Uptime**: Active since {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
📡 **Exchange**: MEXC (public data)
🎯 **Last Update ID**: {last_update_id}
💓 **Heartbeat**: Active

**Features Active:**
• Multi-timeframe analysis ✅
• Fibonacci retracement ✅ (big caps only)
• SL/TP calculation ✅
• Volume confirmation ✅
• ATR filter ✅

**Commands:**
/coin SYMBOL TIMEFRAME - Get signal
/help - Show detailed help
/status - Show bot status
"""
                    msg_id = telegram.send_message(status_text, chat_id=chat_id)
                    if msg_id:
                        safe_delete_message(chat_id, msg_id, 45)
                        
        except requests.exceptions.Timeout:
            print("[WARNING] Telegram timeout")
            error_count += 1
            if error_count > 5:
                print("[ERROR] Too many timeouts, resetting connection...")
                time.sleep(10)
                error_count = 0
            else:
                time.sleep(2)
        except Exception as e:
            print(f"[ERROR] {e}")
            error_count += 1
            if error_count > 10:
                print("[FATAL] Too many errors, restarting loop...")
                error_count = 0
                time.sleep(10)
            else:
                time.sleep(5)
        
        time.sleep(1)


if __name__ == "__main__":
    try:
        print("""
╔═══════════════════════════════════════╗
║   🚀 PROFESSIONAL CRYPTO ANALYSIS BOT  ║
║   Multi-Timeframe | Fibonacci | SL/TP  ║
╚═══════════════════════════════════════╝
        """)
        listen_for_commands()
    except KeyboardInterrupt:
        print("\n\n👋 Bot stopped by user")
        print("📌 Last update ID saved for next session")
    except Exception as e:
        print(f"\n[FATAL] {e}")
        import traceback
        traceback.print_exc()