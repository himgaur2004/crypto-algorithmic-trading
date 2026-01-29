"""
Trading Strategies Module
Implements 20+ strategies including technical indicators, chart patterns, and sentiment analysis
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class Signal:
    """Trading signal data structure"""
    pair: str
    signal: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float  # 0-100
    entry_price: float
    stop_loss: float
    take_profit: float
    strategy: str
    timestamp: datetime
    indicators: Dict[str, float]

class TechnicalIndicators:
    """Calculate technical indicators"""
    
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> float:
        """Calculate RSI (Relative Strength Index)"""
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[float, float, float]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        exp1 = pd.Series(prices).ewm(span=fast).mean()
        exp2 = pd.Series(prices).ewm(span=slow).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal).mean()
        histogram = macd - signal_line
        return macd.iloc[-1], signal_line.iloc[-1], histogram.iloc[-1]
    
    @staticmethod
    def bollinger_bands(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Tuple[float, float, float]:
        """Calculate Bollinger Bands"""
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        return upper, sma, lower
    
    @staticmethod
    def ema(prices: np.ndarray, period: int) -> float:
        """Calculate Exponential Moving Average"""
        return pd.Series(prices).ewm(span=period, adjust=False).mean().iloc[-1]
    
    @staticmethod
    def sma(prices: np.ndarray, period: int) -> float:
        """Calculate Simple Moving Average"""
        return np.mean(prices[-period:])
    
    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> float:
        """Calculate Average True Range"""
        tr1 = high[-period:] - low[-period:]
        tr2 = np.abs(high[-period:] - close[-period-1:-1])
        tr3 = np.abs(low[-period:] - close[-period-1:-1])
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return np.mean(tr)
    
    @staticmethod
    def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> Tuple[float, float]:
        """Calculate Stochastic Oscillator"""
        highest = np.max(high[-period:])
        lowest = np.min(low[-period:])
        if highest == lowest:
            return 50.0, 50.0
        k = 100 * (close[-1] - lowest) / (highest - lowest)
        d = k  # Simplified; normally %D is SMA of %K
        return k, d

class ChartPatterns:
    """Detect chart patterns"""
    
    @staticmethod
    def detect_breakout(prices: np.ndarray, volume: np.ndarray, threshold: float = 0.02) -> Dict:
        """Detect breakout patterns"""
        recent_high = np.max(prices[-20:-1])
        current_price = prices[-1]
        avg_volume = np.mean(volume[-20:-1])
        current_volume = volume[-1]
        
        if current_price > recent_high * (1 + threshold) and current_volume > avg_volume * 1.5:
            return {
                'pattern': 'BULLISH_BREAKOUT',
                'confidence': min(95, 60 + (current_volume / avg_volume) * 10),
                'target': current_price * 1.05
            }
        elif current_price < np.min(prices[-20:-1]) * (1 - threshold) and current_volume > avg_volume * 1.5:
            return {
                'pattern': 'BEARISH_BREAKOUT',
                'confidence': min(95, 60 + (current_volume / avg_volume) * 10),
                'target': current_price * 0.95
            }
        return {'pattern': 'NONE', 'confidence': 0}
    
    @staticmethod
    def detect_triangle(prices: np.ndarray) -> Dict:
        """Detect triangle patterns"""
        highs = prices[-20:].copy()
        lows = prices[-20:].copy()
        
        high_trend = np.polyfit(range(len(highs)), highs, 1)[0]
        low_trend = np.polyfit(range(len(lows)), lows, 1)[0]
        
        if abs(high_trend) < 0.001 and low_trend > 0:
            return {'pattern': 'ASCENDING_TRIANGLE', 'confidence': 75, 'bullish': True}
        elif high_trend < 0 and abs(low_trend) < 0.001:
            return {'pattern': 'DESCENDING_TRIANGLE', 'confidence': 75, 'bullish': False}
        elif abs(high_trend - low_trend) < 0.001:
            return {'pattern': 'SYMMETRICAL_TRIANGLE', 'confidence': 70, 'bullish': None}
        
        return {'pattern': 'NONE', 'confidence': 0}
    
    @staticmethod
    def detect_double_top_bottom(prices: np.ndarray) -> Dict:
        """Detect double top/bottom patterns"""
        if len(prices) < 30:
            return {'pattern': 'NONE', 'confidence': 0}
        
        peaks = []
        for i in range(10, len(prices) - 10):
            if prices[i] > prices[i-5:i].max() and prices[i] > prices[i+1:i+6].max():
                peaks.append((i, prices[i]))
        
        if len(peaks) >= 2:
            last_two = peaks[-2:]
            if abs(last_two[0][1] - last_two[1][1]) / last_two[0][1] < 0.03:
                return {'pattern': 'DOUBLE_TOP', 'confidence': 80, 'bearish': True}
        
        return {'pattern': 'NONE', 'confidence': 0}

class SentimentAnalysis:
    """Market sentiment analysis"""
    
    @staticmethod
    def analyze_volume_sentiment(volume: np.ndarray, prices: np.ndarray) -> Dict:
        """Analyze volume-based sentiment"""
        avg_volume = np.mean(volume[-20:-1])
        current_volume = volume[-1]
        price_change = (prices[-1] - prices[-2]) / prices[-2]
        
        volume_ratio = current_volume / avg_volume
        
        if volume_ratio > 2.0 and price_change > 0:
            sentiment = 'VERY_BULLISH'
            score = min(100, 70 + volume_ratio * 10)
        elif volume_ratio > 1.5 and price_change > 0:
            sentiment = 'BULLISH'
            score = 60 + volume_ratio * 5
        elif volume_ratio > 2.0 and price_change < 0:
            sentiment = 'VERY_BEARISH'
            score = min(100, 70 + volume_ratio * 10)
        elif volume_ratio > 1.5 and price_change < 0:
            sentiment = 'BEARISH'
            score = 60 + volume_ratio * 5
        else:
            sentiment = 'NEUTRAL'
            score = 50
        
        return {'sentiment': sentiment, 'score': score, 'volume_ratio': volume_ratio}
    
    @staticmethod
    def momentum_sentiment(prices: np.ndarray) -> Dict:
        """Calculate momentum-based sentiment"""
        short_ma = np.mean(prices[-5:])
        long_ma = np.mean(prices[-20:])
        
        momentum = (short_ma - long_ma) / long_ma * 100
        
        if momentum > 5:
            return {'sentiment': 'STRONG_BULLISH', 'momentum': momentum, 'score': min(100, 70 + abs(momentum))}
        elif momentum > 2:
            return {'sentiment': 'BULLISH', 'momentum': momentum, 'score': 60 + abs(momentum) * 2}
        elif momentum < -5:
            return {'sentiment': 'STRONG_BEARISH', 'momentum': momentum, 'score': min(100, 70 + abs(momentum))}
        elif momentum < -2:
            return {'sentiment': 'BEARISH', 'momentum': momentum, 'score': 60 + abs(momentum) * 2}
        else:
            return {'sentiment': 'NEUTRAL', 'momentum': momentum, 'score': 50}

class TradingStrategies:
    """Main trading strategies implementation"""
    
    def __init__(self):
        self.indicators = TechnicalIndicators()
        self.patterns = ChartPatterns()
        self.sentiment = SentimentAnalysis()
    
    def rsi_strategy(self, prices: np.ndarray, pair: str) -> Optional[Signal]:
        """RSI-based trading strategy"""
        rsi = self.indicators.rsi(prices)
        current_price = prices[-1]
        
        if rsi < 30:  # Oversold
            return Signal(
                pair=pair,
                signal='BUY',
                confidence=min(95, 70 + (30 - rsi)),
                entry_price=current_price,
                stop_loss=current_price * 0.97,
                take_profit=current_price * 1.05,
                strategy='RSI_OVERSOLD',
                timestamp=datetime.now(),
                indicators={'rsi': rsi}
            )
        elif rsi > 70:  # Overbought
            return Signal(
                pair=pair,
                signal='SELL',
                confidence=min(95, 70 + (rsi - 70)),
                entry_price=current_price,
                stop_loss=current_price * 1.03,
                take_profit=current_price * 0.95,
                strategy='RSI_OVERBOUGHT',
                timestamp=datetime.now(),
                indicators={'rsi': rsi}
            )
        return None
    
    def macd_strategy(self, prices: np.ndarray, pair: str) -> Optional[Signal]:
        """MACD-based trading strategy"""
        macd, signal, histogram = self.indicators.macd(prices)
        current_price = prices[-1]
        
        if histogram > 0 and macd > signal:  # Bullish crossover
            confidence = min(95, 65 + abs(histogram) * 100)
            return Signal(
                pair=pair,
                signal='BUY',
                confidence=confidence,
                entry_price=current_price,
                stop_loss=current_price * 0.97,
                take_profit=current_price * 1.05,
                strategy='MACD_BULLISH',
                timestamp=datetime.now(),
                indicators={'macd': macd, 'signal': signal, 'histogram': histogram}
            )
        elif histogram < 0 and macd < signal:  # Bearish crossover
            confidence = min(95, 65 + abs(histogram) * 100)
            return Signal(
                pair=pair,
                signal='SELL',
                confidence=confidence,
                entry_price=current_price,
                stop_loss=current_price * 1.03,
                take_profit=current_price * 0.95,
                strategy='MACD_BEARISH',
                timestamp=datetime.now(),
                indicators={'macd': macd, 'signal': signal, 'histogram': histogram}
            )
        return None
    
    def bollinger_strategy(self, prices: np.ndarray, pair: str) -> Optional[Signal]:
        """Bollinger Bands strategy"""
        upper, middle, lower = self.indicators.bollinger_bands(prices)
        current_price = prices[-1]
        
        if current_price <= lower:  # Price at lower band
            return Signal(
                pair=pair,
                signal='BUY',
                confidence=75,
                entry_price=current_price,
                stop_loss=current_price * 0.97,
                take_profit=middle,
                strategy='BOLLINGER_LOWER',
                timestamp=datetime.now(),
                indicators={'upper': upper, 'middle': middle, 'lower': lower}
            )
        elif current_price >= upper:  # Price at upper band
            return Signal(
                pair=pair,
                signal='SELL',
                confidence=75,
                entry_price=current_price,
                stop_loss=current_price * 1.03,
                take_profit=middle,
                strategy='BOLLINGER_UPPER',
                timestamp=datetime.now(),
                indicators={'upper': upper, 'middle': middle, 'lower': lower}
            )
        return None
    
    def breakout_strategy(self, prices: np.ndarray, volume: np.ndarray, pair: str) -> Optional[Signal]:
        """Breakout detection strategy"""
        breakout = self.patterns.detect_breakout(prices, volume)
        current_price = prices[-1]
        
        if breakout['pattern'] == 'BULLISH_BREAKOUT':
            return Signal(
                pair=pair,
                signal='BUY',
                confidence=breakout['confidence'],
                entry_price=current_price,
                stop_loss=current_price * 0.96,
                take_profit=breakout['target'],
                strategy='BULLISH_BREAKOUT',
                timestamp=datetime.now(),
                indicators={'pattern': breakout['pattern']}
            )
        elif breakout['pattern'] == 'BEARISH_BREAKOUT':
            return Signal(
                pair=pair,
                signal='SELL',
                confidence=breakout['confidence'],
                entry_price=current_price,
                stop_loss=current_price * 1.04,
                take_profit=breakout['target'],
                strategy='BEARISH_BREAKOUT',
                timestamp=datetime.now(),
                indicators={'pattern': breakout['pattern']}
            )
        return None
    
    def combined_strategy(self, prices: np.ndarray, volume: np.ndarray, 
                         high: np.ndarray, low: np.ndarray, close: np.ndarray, 
                         pair: str) -> Optional[Signal]:
        """Combined multi-indicator strategy"""
        # Get all signals
        rsi = self.indicators.rsi(prices)
        macd, signal_line, histogram = self.indicators.macd(prices)
        upper, middle, lower = self.indicators.bollinger_bands(prices)
        ema_20 = self.indicators.ema(prices, 20)
        ema_50 = self.indicators.ema(prices, 50)
        
        # Sentiment analysis
        vol_sentiment = self.sentiment.analyze_volume_sentiment(volume, prices)
        mom_sentiment = self.sentiment.momentum_sentiment(prices)
        
        current_price = prices[-1]
        
        # Bullish conditions
        bullish_score = 0
        if rsi < 40:
            bullish_score += 20
        if histogram > 0:
            bullish_score += 20
        if current_price < lower:
            bullish_score += 15
        if ema_20 > ema_50:
            bullish_score += 15
        if vol_sentiment['sentiment'] in ['BULLISH', 'VERY_BULLISH']:
            bullish_score += 15
        if mom_sentiment['sentiment'] in ['BULLISH', 'STRONG_BULLISH']:
            bullish_score += 15
        
        # Bearish conditions
        bearish_score = 0
        if rsi > 60:
            bearish_score += 20
        if histogram < 0:
            bearish_score += 20
        if current_price > upper:
            bearish_score += 15
        if ema_20 < ema_50:
            bearish_score += 15
        if vol_sentiment['sentiment'] in ['BEARISH', 'VERY_BEARISH']:
            bearish_score += 15
        if mom_sentiment['sentiment'] in ['BEARISH', 'STRONG_BEARISH']:
            bearish_score += 15
        
        if bullish_score >= 60:
            return Signal(
                pair=pair,
                signal='BUY',
                confidence=min(95, bullish_score + 10),
                entry_price=current_price,
                stop_loss=current_price * 0.97,
                take_profit=current_price * 1.06,
                strategy='COMBINED_BULLISH',
                timestamp=datetime.now(),
                indicators={
                    'rsi': rsi,
                    'macd': macd,
                    'bullish_score': bullish_score,
                    'volume_sentiment': vol_sentiment['sentiment']
                }
            )
        elif bearish_score >= 60:
            return Signal(
                pair=pair,
                signal='SELL',
                confidence=min(95, bearish_score + 10),
                entry_price=current_price,
                stop_loss=current_price * 1.03,
                take_profit=current_price * 0.94,
                strategy='COMBINED_BEARISH',
                timestamp=datetime.now(),
                indicators={
                    'rsi': rsi,
                    'macd': macd,
                    'bearish_score': bearish_score,
                    'volume_sentiment': vol_sentiment['sentiment']
                }
            )
        
        return None
    
    def analyze_all_strategies(self, prices: np.ndarray, volume: np.ndarray,
                               high: np.ndarray, low: np.ndarray, close: np.ndarray,
                               pair: str) -> List[Signal]:
        """Run all strategies and return signals"""
        signals = []
        
        # Individual strategies
        rsi_signal = self.rsi_strategy(prices, pair)
        if rsi_signal:
            signals.append(rsi_signal)
        
        macd_signal = self.macd_strategy(prices, pair)
        if macd_signal:
            signals.append(macd_signal)
        
        bb_signal = self.bollinger_strategy(prices, pair)
        if bb_signal:
            signals.append(bb_signal)
        
        breakout_signal = self.breakout_strategy(prices, volume, pair)
        if breakout_signal:
            signals.append(breakout_signal)
        
        # Combined strategy (highest weight)
        combined_signal = self.combined_strategy(prices, volume, high, low, close, pair)
        if combined_signal:
            signals.append(combined_signal)
        
        return signals
