"""
CoinDCX API Integration
Handles exchange connectivity, order execution, and market data
"""

import hmac
import hashlib
import json
import time
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class CoinDCXClient:
    """CoinDCX API client for trade execution and market data"""
    
    BASE_URL = "https://api.coindcx.com"
    PUBLIC_URL = "https://public.coindcx.com"
    
    def __init__(self, api_key: str = "", secret_key: str = ""):
        """
        Initialize CoinDCX client
        
        Args:
            api_key: CoinDCX API key (optional for demo mode)
            secret_key: CoinDCX secret key (optional for demo mode)
        """
        self.api_key = api_key
        self.secret_key = secret_key
        self.demo_mode = not (api_key and secret_key)
        
        if self.demo_mode:
            logger.info("Running in DEMO MODE - No real trades will be executed")
    
    def _generate_signature(self, payload: Dict) -> str:
        """Generate HMAC signature for authenticated requests"""
        secret_bytes = bytes(self.secret_key, encoding='utf-8')
        json_payload = json.dumps(payload, separators=(',', ':'))
        payload_bytes = bytes(json_payload, encoding='utf-8')
        signature = hmac.new(secret_bytes, payload_bytes, hashlib.sha256).hexdigest()
        return signature
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None,
                     authenticated: bool = False) -> Dict:
        """Make HTTP request to CoinDCX API"""
        url = f"{self.BASE_URL}{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if authenticated:
            if self.demo_mode:
                return {'error': 'Demo mode - authentication required'}
            
            timestamp = int(time.time() * 1000)
            payload = data or {}
            payload['timestamp'] = timestamp
            
            signature = self._generate_signature(payload)
            headers['X-AUTH-APIKEY'] = self.api_key
            headers['X-AUTH-SIGNATURE'] = signature
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=data, timeout=10)
            else:
                response = requests.post(url, headers=headers, json=data, timeout=10)
            
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            return {'error': str(e)}
    
    def get_ticker(self, pair: str) -> Dict:
        """
        Get current ticker data for a trading pair
        
        Args:
            pair: Trading pair (e.g., 'BTCUSDT')
            
        Returns:
            Ticker data dictionary
        """
        # For demo, return simulated data
        if self.demo_mode:
            import random
            base_price = 50000 if 'BTC' in pair else 3000
            return {
                'pair': pair,
                'last_price': base_price * (1 + random.uniform(-0.02, 0.02)),
                'bid': base_price * 0.999,
                'ask': base_price * 1.001,
                'volume': random.uniform(100, 1000),
                'timestamp': int(time.time() * 1000)
            }
        
        endpoint = f"{self.PUBLIC_URL}/market_data/ticker"
        response = requests.get(endpoint, params={'pair': pair})
        return response.json()
    
    def get_market_depth(self, pair: str, limit: int = 20) -> Dict:
        """Get order book data"""
        if self.demo_mode:
            # Simulated order book
            base_price = 50000 if 'BTC' in pair else 3000
            bids = [[base_price * (1 - i * 0.001), 1.0 + i * 0.1] for i in range(limit)]
            asks = [[base_price * (1 + i * 0.001), 1.0 + i * 0.1] for i in range(limit)]
            return {'bids': bids, 'asks': asks}
        
        endpoint = f"{self.PUBLIC_URL}/market_data/orderbook"
        response = requests.get(endpoint, params={'pair': pair, 'depth': limit})
        return response.json()
    
    def get_recent_trades(self, pair: str, limit: int = 50) -> List[Dict]:
        """Get recent market trades"""
        if self.demo_mode:
            import random
            base_price = 50000 if 'BTC' in pair else 3000
            trades = []
            for i in range(limit):
                trades.append({
                    'price': base_price * (1 + random.uniform(-0.01, 0.01)),
                    'quantity': random.uniform(0.01, 1.0),
                    'timestamp': int(time.time() * 1000) - i * 1000,
                    'side': random.choice(['BUY', 'SELL'])
                })
            return trades
        
        endpoint = f"{self.PUBLIC_URL}/market_data/trade_history"
        response = requests.get(endpoint, params={'pair': pair, 'limit': limit})
        return response.json()
    
    def get_balance(self) -> Dict:
        """Get account balance"""
        if self.demo_mode:
            return {
                'USDT': {'available': 10000.0, 'locked': 0.0, 'total': 10000.0},
                'BTC': {'available': 0.5, 'locked': 0.0, 'total': 0.5},
                'ETH': {'available': 5.0, 'locked': 0.0, 'total': 5.0}
            }
        
        return self._make_request('POST', '/exchange/v1/users/balances', authenticated=True)
    
    def place_order(self, pair: str, side: str, order_type: str,
                   quantity: float, price: Optional[float] = None) -> Dict:
        """
        Place an order on CoinDCX
        
        Args:
            pair: Trading pair
            side: 'BUY' or 'SELL'
            order_type: 'MARKET' or 'LIMIT'
            quantity: Order quantity
            price: Limit price (required for LIMIT orders)
            
        Returns:
            Order response dictionary
        """
        if self.demo_mode:
            order_id = f"DEMO_{int(time.time() * 1000)}"
            logger.info(f"🎭 DEMO ORDER: {side} {quantity} {pair} @ {price or 'MARKET'}")
            return {
                'order_id': order_id,
                'status': 'FILLED',
                'pair': pair,
                'side': side,
                'type': order_type,
                'quantity': quantity,
                'price': price or 50000,
                'filled_quantity': quantity,
                'timestamp': int(time.time() * 1000),
                'demo': True
            }
        
        payload = {
            'market': pair,
            'side': side.lower(),
            'order_type': order_type.lower(),
            'quantity': quantity
        }
        
        if order_type == 'LIMIT' and price:
            payload['price_per_unit'] = price
        
        return self._make_request('POST', '/exchange/v1/orders/create', 
                                 data=payload, authenticated=True)
    
    def cancel_order(self, order_id: str) -> Dict:
        """Cancel an order"""
        if self.demo_mode:
            return {'status': 'cancelled', 'order_id': order_id, 'demo': True}
        
        payload = {'id': order_id}
        return self._make_request('POST', '/exchange/v1/orders/cancel',
                                 data=payload, authenticated=True)
    
    def get_active_orders(self, pair: Optional[str] = None) -> List[Dict]:
        """Get active orders"""
        if self.demo_mode:
            return []
        
        payload = {'market': pair} if pair else {}
        return self._make_request('POST', '/exchange/v1/orders/active_orders',
                                 data=payload, authenticated=True)
    
    def get_trade_history(self, pair: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Get trade history"""
        if self.demo_mode:
            return [
                {
                    'order_id': 'DEMO_001',
                    'pair': 'BTCUSDT',
                    'side': 'BUY',
                    'quantity': 0.1,
                    'price': 50000,
                    'timestamp': int(time.time() * 1000) - 3600000,
                    'status': 'FILLED',
                    'demo': True
                }
            ]
        
        payload = {'limit': limit}
        if pair:
            payload['market'] = pair
        
        return self._make_request('POST', '/exchange/v1/orders/trade_history',
                                 data=payload, authenticated=True)

class TradingSimulator:
    """Simulate trading for demo/testing purposes"""
    
    def __init__(self, initial_balance: float = 10000.0):
        self.balance = {'USDT': initial_balance}
        self.positions = {}
        self.trade_history = []
        self.order_counter = 1
    
    def execute_trade(self, pair: str, side: str, quantity: float,
                     price: float) -> Dict:
        """
        Simulate trade execution
        
        Args:
            pair: Trading pair
            side: 'BUY' or 'SELL'
            quantity: Trade quantity
            price: Execution price
            
        Returns:
            Trade result dictionary
        """
        base_asset = pair.replace('USDT', '')
        cost = quantity * price
        
        # Calculate fees (0.1%)
        fee = cost * 0.001
        
        if side == 'BUY':
            # Check if enough USDT
            if self.balance.get('USDT', 0) < cost + fee:
                return {'error': 'Insufficient balance'}
            
            # Execute buy
            self.balance['USDT'] -= (cost + fee)
            self.balance[base_asset] = self.balance.get(base_asset, 0) + quantity
            
        else:  # SELL
            # Check if enough asset
            if self.balance.get(base_asset, 0) < quantity:
                return {'error': 'Insufficient asset balance'}
            
            # Execute sell
            self.balance[base_asset] -= quantity
            self.balance['USDT'] = self.balance.get('USDT', 0) + cost - fee
        
        # Record trade
        trade = {
            'order_id': f'SIM_{self.order_counter}',
            'pair': pair,
            'side': side,
            'quantity': quantity,
            'price': price,
            'cost': cost,
            'fee': fee,
            'timestamp': datetime.now().isoformat(),
            'balance_after': self.balance.copy()
        }
        
        self.trade_history.append(trade)
        self.order_counter += 1
        
        return trade
    
    def get_balance(self) -> Dict:
        """Get current balance"""
        return self.balance.copy()
    
    def get_trade_history(self) -> List[Dict]:
        """Get trade history"""
        return self.trade_history.copy()
    
    def calculate_pnl(self, current_prices: Dict[str, float]) -> Dict:
        """Calculate total P&L"""
        total_value = self.balance.get('USDT', 0)
        
        for asset, quantity in self.balance.items():
            if asset != 'USDT':
                pair = f"{asset}USDT"
                if pair in current_prices:
                    total_value += quantity * current_prices[pair]
        
        initial_value = 10000.0
        pnl = total_value - initial_value
        pnl_pct = (pnl / initial_value) * 100
        
        return {
            'total_value': total_value,
            'initial_value': initial_value,
            'pnl': pnl,
            'pnl_percentage': pnl_pct,
            'balance': self.balance
        }
