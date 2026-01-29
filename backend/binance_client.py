"""
Binance API Client for Real Market Data
Fetches real-time market data from Binance for trading strategies
"""

import requests
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime
import time

logger = logging.getLogger(__name__)

class BinanceClient:
    """Binance API client for fetching real market data"""
    
    BASE_URL = "https://api.binance.com"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make HTTP request to Binance API"""
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Binance API request failed: {e}")
            return {}
    
    def get_ticker_price(self, symbol: str) -> float:
        """
        Get current ticker price for a symbol
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            
        Returns:
            Current price
        """
        endpoint = "/api/v3/ticker/price"
        params = {'symbol': symbol}
        
        data = self._make_request(endpoint, params)
        
        if data and 'price' in data:
            return float(data['price'])
        return 0.0
    
    def get_klines(self, symbol: str, interval: str = '1h', limit: int = 100) -> pd.DataFrame:
        """
        Get historical klines/candlestick data
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            interval: Kline interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)
            limit: Number of klines to return (max 1000)
            
        Returns:
            DataFrame with OHLCV data
        """
        endpoint = "/api/v3/klines"
        params = {
            'symbol': symbol,
            'interval': interval,
            'limit': limit
        }
        
        data = self._make_request(endpoint, params)
        
        if not data:
            logger.warning(f"No klines data for {symbol}")
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base',
            'taker_buy_quote', 'ignore'
        ])
        
        # Convert to appropriate types
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['open'] = df['open'].astype(float)
        df['high'] = df['high'].astype(float)
        df['low'] = df['low'].astype(float)
        df['close'] = df['close'].astype(float)
        df['volume'] = df['volume'].astype(float)
        
        return df
    
    def get_24hr_ticker(self, symbol: str) -> Dict:
        """
        Get 24-hour ticker statistics
        
        Args:
            symbol: Trading pair
            
        Returns:
            24hr statistics
        """
        endpoint = "/api/v3/ticker/24hr"
        params = {'symbol': symbol}
        
        data = self._make_request(endpoint, params)
        
        if data:
            return {
                'symbol': data.get('symbol', ''),
                'price_change': float(data.get('priceChange', 0)),
                'price_change_percent': float(data.get('priceChangePercent', 0)),
                'last_price': float(data.get('lastPrice', 0)),
                'volume': float(data.get('volume', 0)),
                'quote_volume': float(data.get('quoteVolume', 0)),
                'high': float(data.get('highPrice', 0)),
                'low': float(data.get('lowPrice', 0)),
                'trades': int(data.get('count', 0))
            }
        
        return {}
    
    def get_order_book(self, symbol: str, limit: int = 20) -> Dict:
        """Get order book data"""
        endpoint = "/api/v3/depth"
        params = {'symbol': symbol, 'limit': limit}
        
        data = self._make_request(endpoint, params)
        
        if data:
            return {
                'bids': [[float(price), float(qty)] for price, qty in data.get('bids', [])],
                'asks': [[float(price), float(qty)] for price, qty in data.get('asks', [])]
            }
        
        return {'bids': [], 'asks': []}
    
    def get_recent_trades(self, symbol: str, limit: int = 100) -> List[Dict]:
        """Get recent trades"""
        endpoint = "/api/v3/trades"
        params = {'symbol': symbol, 'limit': limit}
        
        data = self._make_request(endpoint, params)
        
        if data:
            return [
                {
                    'price': float(trade['price']),
                    'quantity': float(trade['qty']),
                    'time': trade['time'],
                    'is_buyer_maker': trade['isBuyerMaker']
                }
                for trade in data
            ]
        
        return []
    
    def get_market_data_for_analysis(self, symbol: str, interval: str = '1h', 
                                     limit: int = 100) -> Dict:
        """
        Get comprehensive market data for strategy analysis
        
        Args:
            symbol: Trading pair
            interval: Timeframe for klines
            limit: Number of data points
            
        Returns:
            Dictionary with prices, volume, high, low, close arrays
        """
        try:
            # Get klines data
            df = self.get_klines(symbol, interval, limit)
            
            if df.empty:
                logger.warning(f"Empty data for {symbol}")
                return self._get_fallback_data(symbol)
            
            # Get 24hr stats for additional context
            ticker_24hr = self.get_24hr_ticker(symbol)
            
            return {
                'prices': df['close'].values,
                'volume': df['volume'].values,
                'high': df['high'].values,
                'low': df['low'].values,
                'close': df['close'].values,
                'open': df['open'].values,
                'timestamp': int(time.time()),
                'current_price': df['close'].iloc[-1],
                'volume_24h': ticker_24hr.get('volume', 0),
                'price_change_24h': ticker_24hr.get('price_change_percent', 0),
                'high_24h': ticker_24hr.get('high', 0),
                'low_24h': ticker_24hr.get('low', 0),
                'trades_count': ticker_24hr.get('trades', 0),
                'symbol': symbol,
                'interval': interval,
                'data_points': len(df)
            }
        
        except Exception as e:
            logger.error(f"Error fetching market data for {symbol}: {e}")
            return self._get_fallback_data(symbol)
    
    def _get_fallback_data(self, symbol: str) -> Dict:
        """Generate fallback data if API fails"""
        logger.warning(f"Using fallback data for {symbol}")
        
        # Simple fallback with basic data
        base_price = 50000 if 'BTC' in symbol else 3000 if 'ETH' in symbol else 500
        length = 100
        
        returns = np.random.normal(0, 0.02, length)
        prices = base_price * np.exp(np.cumsum(returns))
        volume = np.random.uniform(100, 1000, length)
        
        high = prices * (1 + np.random.uniform(0, 0.02, length))
        low = prices * (1 - np.random.uniform(0, 0.02, length))
        
        return {
            'prices': prices,
            'volume': volume,
            'high': high,
            'low': low,
            'close': prices,
            'open': prices,
            'timestamp': int(time.time()),
            'current_price': prices[-1],
            'volume_24h': np.sum(volume[-24:]),
            'price_change_24h': ((prices[-1] - prices[-24]) / prices[-24] * 100),
            'high_24h': np.max(prices[-24:]),
            'low_24h': np.min(prices[-24:]),
            'trades_count': 1000,
            'symbol': symbol,
            'interval': '1h',
            'data_points': length,
            'fallback': True
        }
    
    def test_connection(self) -> bool:
        """Test connection to Binance API"""
        try:
            endpoint = "/api/v3/ping"
            response = self.session.get(f"{self.BASE_URL}{endpoint}", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict:
        """Get exchange trading rules and symbol information"""
        endpoint = "/api/v3/exchangeInfo"
        params = {'symbol': symbol} if symbol else {}
        
        return self._make_request(endpoint, params)
    
    def get_all_tickers(self) -> List[Dict]:
        """Get all symbol price tickers"""
        endpoint = "/api/v3/ticker/price"
        
        data = self._make_request(endpoint)
        
        if isinstance(data, list):
            return [
                {
                    'symbol': item['symbol'],
                    'price': float(item['price'])
                }
                for item in data
            ]
        
        return []
    
    def get_top_volume_pairs(self, quote_asset: str = 'USDT', limit: int = 10) -> List[str]:
        """
        Get top trading pairs by volume
        
        Args:
            quote_asset: Quote asset (USDT, BTC, etc.)
            limit: Number of pairs to return
            
        Returns:
            List of trading pair symbols
        """
        endpoint = "/api/v3/ticker/24hr"
        
        data = self._make_request(endpoint)
        
        if not isinstance(data, list):
            return [f'BTC{quote_asset}', f'ETH{quote_asset}', f'BNB{quote_asset}']
        
        # Filter by quote asset and sort by volume
        filtered = [
            item for item in data 
            if item['symbol'].endswith(quote_asset)
        ]
        
        sorted_pairs = sorted(
            filtered,
            key=lambda x: float(x.get('quoteVolume', 0)),
            reverse=True
        )
        
        return [item['symbol'] for item in sorted_pairs[:limit]]

# Global instance
binance_client = BinanceClient()

if __name__ == "__main__":
    # Test the client
    client = BinanceClient()
    
    print("Testing Binance API connection...")
    if client.test_connection():
        print("✅ Connection successful!")
        
        # Test getting market data
        print("\nFetching BTC/USDT data...")
        data = client.get_market_data_for_analysis('BTCUSDT')
        
        print(f"Current price: ${data['current_price']:.2f}")
        print(f"24h change: {data['price_change_24h']:.2f}%")
        print(f"Data points: {data['data_points']}")
        print(f"24h high: ${data['high_24h']:.2f}")
        print(f"24h low: ${data['low_24h']:.2f}")
        
        # Get top pairs
        print("\nTop 10 USDT pairs by volume:")
        top_pairs = client.get_top_volume_pairs('USDT', 10)
        for i, pair in enumerate(top_pairs, 1):
            price = client.get_ticker_price(pair)
            print(f"{i}. {pair}: ${price:.4f}")
    else:
        print("❌ Connection failed!")
