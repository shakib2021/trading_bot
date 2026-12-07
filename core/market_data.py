import ccxt
import time

class MarketData:
    def __init__(self):
        # 🔥 PUBLIC DATA ONLY (NO API KEY)
        self.exchange = ccxt.mexc({
            "enableRateLimit": True,
            "timeout": 30000,  # 30 second timeout
        })

    def get_ticker(self, symbol, retry=2):
        """Get ticker with retry logic"""
        for attempt in range(retry):
            try:
                ticker = self.exchange.fetch_ticker(symbol)
                return ticker
            except Exception as e:
                print(f"[ERROR] Ticker attempt {attempt+1}/{retry}: {e}")
                if attempt < retry - 1:
                    time.sleep(1)
        return None

    def get_ohlcv(self, symbol, timeframe="1m", limit=50):
        """Get OHLCV data with error handling"""
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
            return ohlcv
        except Exception as e:
            print(f"[ERROR] OHLCV {symbol} {timeframe}: {e}")
            return None

    def map_timeframe(self, timeframe):
        """Map timeframe to MEXC supported format"""
        # MEXC supported: 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1M
        mapping = {
            "12h": "1d",  # MEXC doesn't have 12h, use 1d instead
            "24h": "1d",
            "2h": "1h",   # Fallback to 1h
            "3h": "1h",
            "6h": "4h",
            "8h": "4h",
        }
        return mapping.get(timeframe, timeframe)

    def get_higher_timeframe(self, current_timeframe):
        """Get higher timeframe based on current timeframe"""
        timeframe_hierarchy = {
            "1m": "5m",
            "5m": "15m",
            "15m": "30m",  # MEXC supports 30m
            "30m": "1h",
            "1h": "4h",
            "4h": "1d",
            "1d": "1w",
            "1w": "1M"
        }
        return timeframe_hierarchy.get(current_timeframe, "1d")

    def get_multi_timeframe_data(self, symbol, timeframe):
        """Fetch both current and higher timeframe data"""
        try:
            # Map unsupported timeframes to supported ones
            mapped_timeframe = self.map_timeframe(timeframe)
            print(f"[DATA] Fetching {symbol} {mapped_timeframe} (requested: {timeframe})")
            
            current_ohlcv = self.get_ohlcv(symbol, timeframe=mapped_timeframe, limit=100)
            
            if not current_ohlcv:
                print(f"[DATA] Failed to get current timeframe data")
                return None, None
            
            higher_tf = self.get_higher_timeframe(mapped_timeframe)
            print(f"[DATA] Fetching higher TF: {higher_tf}")
            
            higher_ohlcv = self.get_ohlcv(symbol, timeframe=higher_tf, limit=50)
            
            return current_ohlcv, higher_ohlcv
            
        except Exception as e:
            print(f"[MULTI TIMEFRAME ERROR] {e}")
            return None, None

    def get_supported_timeframes(self):
        """Return list of supported timeframes"""
        return ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"]