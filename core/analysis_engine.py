import pandas as pd
import time

class AnalysisEngine:
    """Professional Crypto Trader Analysis Engine with Fibonacci"""

    def calculate_rsi(self, prices, period=14):
        """Calculate RSI"""
        try:
            if len(prices) < period:
                return 50.0
                
            df = pd.DataFrame(prices, columns=["close"])
            delta = df["close"].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return float(rsi.iloc[-1]) if len(rsi) > 0 else 50.0
        except Exception as e:
            print(f"[RSI ERROR] {e}")
            return 50.0

    def calculate_ema(self, prices, period=20):
        """Calculate EMA"""
        try:
            if len(prices) < period:
                return float(prices[-1]) if prices else 0
            df = pd.DataFrame(prices, columns=["close"])
            ema = df["close"].ewm(span=period, adjust=False).mean()
            return float(ema.iloc[-1]) if len(ema) > 0 else float(prices[-1])
        except Exception as e:
            print(f"[EMA ERROR] {e}")
            return float(prices[-1]) if prices else 0

    def calculate_macd(self, prices):
        """Calculate MACD with histogram direction"""
        try:
            if len(prices) < 26:
                return {"direction": "NEUTRAL", "expanding": False, "value": 0, "trend": "NEUTRAL"}
            
            df = pd.DataFrame(prices, columns=["close"])
            ema_12 = df["close"].ewm(span=12, adjust=False).mean()
            ema_26 = df["close"].ewm(span=26, adjust=False).mean()
            macd = ema_12 - ema_26
            signal = macd.ewm(span=9, adjust=False).mean()
            histogram = macd - signal

            current_hist = float(histogram.iloc[-1]) if len(histogram) > 0 else 0
            prev_hist = float(histogram.iloc[-2]) if len(histogram) > 1 else 0
            prev_2_hist = float(histogram.iloc[-3]) if len(histogram) > 2 else 0

            expanding = abs(current_hist) > abs(prev_hist)
            direction = "UP" if current_hist > 0 else "DOWN"
            
            # Check if MACD is losing momentum (divergence)
            losing_momentum = abs(current_hist) < abs(prev_hist) and prev_hist > prev_2_hist
            
            return {
                "direction": direction, 
                "expanding": expanding, 
                "value": current_hist,
                "losing_momentum": losing_momentum
            }
        except Exception as e:
            print(f"[MACD ERROR] {e}")
            return {"direction": "NEUTRAL", "expanding": False, "value": 0, "losing_momentum": False}

    def get_ema_alignment(self, prices):
        """Check EMA alignment"""
        try:
            if len(prices) < 200:
                return "NEUTRAL", 0
                
            ema_20 = self.calculate_ema(prices, 20)
            ema_50 = self.calculate_ema(prices, 50)
            ema_200 = self.calculate_ema(prices, 200)

            if ema_20 > ema_50 > ema_200:
                return "BULLISH", 2
            elif ema_20 > ema_50:
                return "BULLISH", 1
            elif ema_200 > ema_50 > ema_20:
                return "BEARISH", 2
            elif ema_200 > ema_50:
                return "BEARISH", 1
            else:
                return "NEUTRAL", 0
        except Exception as e:
            print(f"[EMA ALIGN ERROR] {e}")
            return "NEUTRAL", 0

    def analyze_volume(self, ohlcv):
        """Volume analysis with surge detection"""
        try:
            if len(ohlcv) < 20:
                return {"strong": False, "ratio": 1.0, "surge": False}
            
            volumes = [c[5] for c in ohlcv[-20:]]
            current_volume = volumes[-1]
            avg_volume = sum(volumes[:-1]) / len(volumes[:-1]) if len(volumes) > 1 else 1
            
            ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
            strong = current_volume > avg_volume * 1.2
            surge = current_volume > avg_volume * 2.0
            
            return {"strong": strong, "ratio": ratio, "surge": surge}
        except Exception as e:
            print(f"[VOLUME ERROR] {e}")
            return {"strong": False, "ratio": 1.0, "surge": False}

    def detect_trend(self, prices):
        """Trend detection with chop filter - FIXED logic"""
        try:
            if len(prices) < 20:
                return "NEUTRAL"
            
            # Check for chop/range
            recent_prices = prices[-14:]
            price_range = (max(recent_prices) - min(recent_prices)) / min(recent_prices)
            
            if price_range < 0.03:
                return "CHOP"
            
            ema_20 = self.calculate_ema(prices, 20)
            ema_50 = self.calculate_ema(prices, 50)
            current = prices[-1]
            
            # FIXED: Clearer trend definition
            if current > ema_20 and ema_20 > ema_50:
                return "UPTREND"
            elif current < ema_20 and ema_20 < ema_50:
                return "DOWNTREND"
            elif current > ema_20:
                return "WEAK_UPTREND"
            elif current < ema_20:
                return "WEAK_DOWNTREND"
            else:
                return "NEUTRAL"
        except Exception as e:
            print(f"[TREND ERROR] {e}")
            return "NEUTRAL"

    def calculate_atr(self, ohlcv, period=14):
        """Calculate ATR for volatility"""
        try:
            if len(ohlcv) < period + 1:
                return 0
            
            highs = [c[2] for c in ohlcv[-period-1:]]
            lows = [c[3] for c in ohlcv[-period-1:]]
            closes = [c[4] for c in ohlcv[-period-1:]]
            
            tr_values = []
            for i in range(1, len(highs)):
                hl = highs[i] - lows[i]
                hc = abs(highs[i] - closes[i-1])
                lc = abs(lows[i] - closes[i-1])
                tr = max(hl, hc, lc)
                tr_values.append(tr)
            
            atr = sum(tr_values[-period:]) / period
            return atr
        except Exception as e:
            print(f"[ATR ERROR] {e}")
            return 0

    def find_swing_points(self, ohlcv, lookback=20):
        """Find recent swing highs and lows"""
        try:
            highs = [c[2] for c in ohlcv[-lookback:]]
            lows = [c[3] for c in ohlcv[-lookback:]]
            
            swing_high = max(highs) if highs else None
            swing_low = min(lows) if lows else None
            
            return swing_high, swing_low
        except Exception:
            return None, None

    def calculate_fibonacci(self, ohlcv, lookback=50):
        """Calculate Fibonacci retracement levels from recent swing"""
        try:
            if len(ohlcv) < lookback:
                return None
            
            highs = [c[2] for c in ohlcv[-lookback:]]
            lows = [c[3] for c in ohlcv[-lookback:]]
            
            swing_high = max(highs)
            swing_low = min(lows)
            price_range = swing_high - swing_low
            
            if price_range <= 0:
                return None
            
            retracement = {
                "fib_236": swing_high - (price_range * 0.236),
                "fib_382": swing_high - (price_range * 0.382),
                "fib_500": swing_high - (price_range * 0.5),
                "fib_618": swing_high - (price_range * 0.618),
                "fib_786": swing_high - (price_range * 0.786),
                "swing_high": swing_high,
                "swing_low": swing_low
            }
            
            extensions = {
                "tp_1": swing_high + (price_range * 0.618) if swing_high else None,
                "tp_2": swing_high + (price_range * 1.0) if swing_high else None,
                "tp_3": swing_high + (price_range * 1.618) if swing_high else None
            }
            
            return {"retracement": retracement, "extensions": extensions, "range": price_range}
            
        except Exception as e:
            print(f"[FIB ERROR] {e}")
            return None

    def check_fib_confluence(self, price, fib_data):
        """Check if price is near any Fibonacci level"""
        if not fib_data:
            return None, 0, None
        
        retracement = fib_data["retracement"]
        fib_levels_to_check = ["fib_236", "fib_382", "fib_500", "fib_618", "fib_786"]
        
        for level_name in fib_levels_to_check:
            level_price = retracement[level_name]
            if level_price:
                distance_pct = abs((price - level_price) / level_price) * 100
                
                if distance_pct < 0.5:
                    display_name = level_name.replace("fib_", "").replace("_", ".")
                    return display_name, distance_pct, level_price
        
        return None, 0, None

    def should_use_fib(self, symbol, volume_ratio):
        """Determine if Fibonacci should be used"""
        big_caps = ["BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "MATIC"]
        base_symbol = symbol.replace("/USDT", "").upper()
        
        if base_symbol in big_caps or volume_ratio > 1.5:
            return True
        return False

    def calculate_sl_tp(self, price, signal, fib_data, atr):
        """Calculate Stop Loss and Take Profit levels"""
        if signal not in ["BUY", "STRONG BUY", "SELL", "STRONG SELL"]:
            return None, None, None, None
        
        if not fib_data:
            # Fallback: Use ATR-based SL/TP
            if signal in ["BUY", "STRONG BUY"]:
                sl = price - (atr * 1.5)
                tp1 = price + (atr * 1.5)
                tp2 = price + (atr * 2.5)
                tp3 = price + (atr * 4.0)
            else:
                sl = price + (atr * 1.5)
                tp1 = price - (atr * 1.5)
                tp2 = price - (atr * 2.5)
                tp3 = price - (atr * 4.0)
            return sl, tp1, tp2, tp3
        
        retracement = fib_data["retracement"]
        extensions = fib_data["extensions"]
        swing_high = retracement["swing_high"]
        swing_low = retracement["swing_low"]
        
        if signal in ["BUY", "STRONG BUY"]:
            sl = min(retracement["fib_786"], swing_low) * 0.99
            tp1 = extensions["tp_1"] if extensions["tp_1"] else price * 1.02
            tp2 = extensions["tp_2"] if extensions["tp_2"] else price * 1.05
            tp3 = extensions["tp_3"] if extensions["tp_3"] else price * 1.10
            
        else:  # SELL signals
            sl = max(retracement["fib_786"], swing_high) * 1.01
            tp1 = extensions["tp_1"] if extensions["tp_1"] else price * 0.98
            tp2 = extensions["tp_2"] if extensions["tp_2"] else price * 0.95
            tp3 = extensions["tp_3"] if extensions["tp_3"] else price * 0.90
        
        return sl, tp1, tp2, tp3

    def generate_signal(self, price, ohlcv, ohlcv_higher=None, symbol=""):
        """
        Professional signal generation with FIXED logic
        """
        start_time = time.time()
        
        try:
            if not ohlcv or len(ohlcv) < 20:
                return "NEUTRAL", 0, [], None, None, None, None
            
            if price is None or price <= 0:
                return "NEUTRAL", 0, [], None, None, None, None
            
            print(f"[SIGNAL] Analyzing {symbol} at {price:.4f}")
            
            confluences = 0
            bullish = 0
            bearish = 0
            reasons = []

            closes = [float(c[4]) for c in ohlcv]
            
            # ===== VOLATILITY FILTER =====
            atr = self.calculate_atr(ohlcv)
            atr_percent = (atr / price) * 100 if price > 0 else 0
            
            if atr_percent < 0.3:
                return "NEUTRAL", 0, ["Low volatility"], None, None, None, None

            # ===== VOLUME ANALYSIS =====
            vol = self.analyze_volume(ohlcv)
            volume_ratio = vol["ratio"]
            
            # ===== TREND (MOST IMPORTANT) =====
            trend = self.detect_trend(closes)
            print(f"[SIGNAL] Trend: {trend}")
            
            if trend == "CHOP":
                return "NEUTRAL", 0, ["Choppy market"], None, None, None, None
            
            # FIXED: Trend scoring
            if trend == "UPTREND":
                bullish += 3
                confluences += 3
                reasons.append("Strong uptrend confirmed")
            elif trend == "WEAK_UPTREND":
                bullish += 1
                confluences += 1
                reasons.append("Weak uptrend")
            elif trend == "DOWNTREND":
                bearish += 3
                confluences += 3
                reasons.append("Strong downtrend confirmed")
            elif trend == "WEAK_DOWNTREND":
                bearish += 1
                confluences += 1
                reasons.append("Weak downtrend")

            # ===== HIGHER TIMEFRAME =====
            if ohlcv_higher and len(ohlcv_higher) > 20:
                htf_closes = [float(c[4]) for c in ohlcv_higher]
                htf_trend = self.detect_trend(htf_closes)
                
                if htf_trend in ["UPTREND", "WEAK_UPTREND"] and trend in ["UPTREND", "WEAK_UPTREND"]:
                    bullish += 2
                    confluences += 2
                    reasons.append("HTF & LTF bullish alignment")
                elif htf_trend in ["DOWNTREND", "WEAK_DOWNTREND"] and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                    bearish += 2
                    confluences += 2
                    reasons.append("HTF & LTF bearish alignment")

            # ===== RSI (FIXED: Add divergence detection) =====
            rsi = self.calculate_rsi(closes)
            print(f"[SIGNAL] RSI: {rsi:.2f}")
            
            # FIXED: RSI should match trend
            if trend in ["UPTREND", "WEAK_UPTREND"]:
                if rsi < 40:  # Bullish: RSI cooling off in uptrend
                    bullish += 2
                    confluences += 2
                    reasons.append(f"RSI {rsi:.0f} - cooling in uptrend (bullish)")
                elif rsi > 75:  # Bearish signal in uptrend (overextended)
                    bearish += 2
                    confluences += 2
                    reasons.append(f"RSI {rsi:.0f} - overbought in uptrend (warning)")
                elif rsi > 85:  # Extreme overbought - potential reversal
                    bearish += 3
                    confluences += 3
                    reasons.append(f"RSI {rsi:.0f} - extreme overbought (reversal warning)")
                else:
                    bullish += 1
                    confluences += 1
                    reasons.append(f"RSI {rsi:.0f} - neutral in uptrend")
                    
            elif trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                if rsi > 60:  # Bearish: RSI bouncing in downtrend
                    bearish += 2
                    confluences += 2
                    reasons.append(f"RSI {rsi:.0f} - bouncing in downtrend (bearish)")
                elif rsi < 25:  # Bullish signal in downtrend (oversold)
                    bullish += 2
                    confluences += 2
                    reasons.append(f"RSI {rsi:.0f} - oversold in downtrend (bounce potential)")
                elif rsi < 20:
                    bullish += 3
                    confluences += 3
                    reasons.append(f"RSI {rsi:.0f} - extreme oversold (reversal potential)")
                else:
                    bearish += 1
                    confluences += 1
                    reasons.append(f"RSI {rsi:.0f} - neutral in downtrend")

            # ===== EMA ALIGNMENT =====
            ema_align, ema_strength = self.get_ema_alignment(closes)
            
            if ema_align == "BULLISH" and trend in ["UPTREND", "WEAK_UPTREND"]:
                bullish += ema_strength
                confluences += ema_strength
                reasons.append("EMA bullish alignment")
            elif ema_align == "BEARISH" and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                bearish += ema_strength
                confluences += ema_strength
                reasons.append("EMA bearish alignment")

            # ===== MACD (FIXED: Check for divergence) =====
            macd = self.calculate_macd(closes)
            
            if macd["expanding"]:
                if macd["direction"] == "UP" and trend in ["UPTREND", "WEAK_UPTREND"]:
                    bullish += 1
                    confluences += 1
                    reasons.append("MACD gaining bullish momentum")
                elif macd["direction"] == "UP" and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                    # MACD up in downtrend = potential reversal
                    bullish += 1
                    confluences += 1
                    reasons.append("MACD bullish divergence in downtrend")
                elif macd["direction"] == "DOWN" and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                    bearish += 1
                    confluences += 1
                    reasons.append("MACD gaining bearish momentum")
                elif macd["direction"] == "DOWN" and trend in ["UPTREND", "WEAK_UPTREND"]:
                    bearish += 1
                    confluences += 1
                    reasons.append("MACD bearish divergence in uptrend")
            
            if macd.get("losing_momentum"):
                if macd["direction"] == "UP" and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                    bullish += 2
                    confluences += 2
                    reasons.append("MACD bullish divergence (losing downward momentum)")

            # ===== VOLUME CONFIRMATION =====
            if vol["strong"]:
                if trend in ["UPTREND", "WEAK_UPTREND"]:
                    bullish += 1
                    reasons.append(f"High volume confirms uptrend ({vol['ratio']:.1f}x)")
                elif trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                    bearish += 1
                    reasons.append(f"High volume confirms downtrend ({vol['ratio']:.1f}x)")
                confluences += 1

            # ===== SUPPORT/RESISTANCE =====
            swing_high, swing_low = self.find_swing_points(ohlcv)
            
            if swing_low and trend in ["UPTREND", "WEAK_UPTREND"]:
                dist_support = ((price - swing_low) / swing_low * 100)
                if 0 < dist_support < 3:
                    bullish += 1
                    confluences += 1
                    reasons.append(f"Near support (${swing_low:.4f})")
            
            if swing_high and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                dist_resistance = ((swing_high - price) / price * 100)
                if 0 < dist_resistance < 3:
                    bearish += 1
                    confluences += 1
                    reasons.append(f"Near resistance (${swing_high:.4f})")
            
            # Check for resistance in uptrend (sell signal)
            if swing_high and trend in ["UPTREND", "WEAK_UPTREND"]:
                dist_resistance = ((swing_high - price) / price * 100)
                if 0 < dist_resistance < 2 and rsi > 70:
                    bearish += 2
                    confluences += 2
                    reasons.append(f"At resistance ({dist_resistance:.1f}%) + overbought")

            # ===== FIBONACCI =====
            fib_data = None
            use_fib = self.should_use_fib(symbol, volume_ratio)
            
            if use_fib:
                fib_data = self.calculate_fibonacci(ohlcv)
                if fib_data:
                    fib_level, fib_distance, fib_price = self.check_fib_confluence(price, fib_data)
                    
                    if fib_level:
                        if fib_level in ["0.382", "0.5", "0.618"] and trend in ["UPTREND", "WEAK_UPTREND"]:
                            bullish += 2
                            confluences += 2
                            reasons.append(f"Fib {fib_level} support in uptrend")
                        elif fib_level in ["0.382", "0.5", "0.618"] and trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                            bearish += 2
                            confluences += 2
                            reasons.append(f"Fib {fib_level} resistance in downtrend")

            print(f"[SIGNAL] Bullish: {bullish}, Bearish: {bearish}, Confluences: {confluences}")

            # ===== CHECK MINIMUM CONFLUENCES =====
            if confluences < 3:
                return "NEUTRAL", 0, [f"Only {confluences}/3 confluences"], None, None, None, None

            # ===== FINAL SIGNAL (FIXED: Must align with trend) =====
            net_score = bullish - bearish
            signal = "NEUTRAL"
            confidence = 0
            
            # FIXED: Stronger weight on trend
            if trend in ["UPTREND", "WEAK_UPTREND"]:
                if net_score >= 2:
                    signal = "STRONG BUY" if net_score >= 4 else "BUY"
                    confidence = min(85, 65 + net_score * 3)
                elif net_score <= -2:
                    # Counter-trend signal (only if strong reversal signals)
                    if rsi > 80 or (swing_high and (swing_high - price)/price < 0.02):
                        signal = "SELL" if net_score <= -3 else "NEUTRAL"
                        confidence = min(70, 55 + abs(net_score) * 2)
                    else:
                        signal = "NEUTRAL"
                        confidence = 0
                else:
                    signal = "NEUTRAL"
                    confidence = 0
                    
            elif trend in ["DOWNTREND", "WEAK_DOWNTREND"]:
                if net_score <= -2:
                    signal = "STRONG SELL" if net_score <= -4 else "SELL"
                    confidence = min(85, 65 + abs(net_score) * 3)
                elif net_score >= 2:
                    # Counter-trend signal (only if strong reversal signals)
                    if rsi < 25 or (swing_low and (price - swing_low)/price < 0.02):
                        signal = "BUY" if net_score >= 3 else "NEUTRAL"
                        confidence = min(70, 55 + net_score * 2)
                    else:
                        signal = "NEUTRAL"
                        confidence = 0
                else:
                    signal = "NEUTRAL"
                    confidence = 0
            else:
                signal = "NEUTRAL"
                confidence = 0

            print(f"[SIGNAL] Result: {signal} ({confidence}%)")

            if confidence < 65 or signal == "NEUTRAL":
                return "NEUTRAL", 0, [f"Low confidence ({confidence}%)"], None, None, None, None

            # ===== CALCULATE SL/TP =====
            sl, tp1, tp2, tp3 = self.calculate_sl_tp(price, signal, fib_data, atr)
            
            elapsed = time.time() - start_time
            print(f"[SIGNAL] Done in {elapsed:.2f}s")
            
            return signal, int(confidence), reasons[:6], sl, tp1, tp2, tp3

        except Exception as e:
            print(f"[SIGNAL ERROR] {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return "NEUTRAL", 0, [f"Error: {str(e)[:40]}"], None, None, None, None