"""
Risk Management Module
Implements dynamic position sizing, stop-loss, and risk controls
"""

import numpy as np
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

@dataclass
class RiskParameters:
    """Risk management parameters"""
    max_risk_per_trade: float = 0.02  # 2% max risk per trade
    max_portfolio_risk: float = 0.05  # 5% max total portfolio risk
    stop_loss_pct: float = 0.03  # 3% default stop-loss
    take_profit_pct: float = 0.06  # 6% default take-profit
    max_position_size: float = 0.10  # 10% max position size
    trailing_stop_enabled: bool = True
    trailing_stop_pct: float = 0.02  # 2% trailing stop

class RiskManager:
    """Dynamic risk management system"""
    
    def __init__(self, params: Optional[RiskParameters] = None):
        self.params = params or RiskParameters()
        self.active_positions: Dict[str, Dict] = {}
        self.total_portfolio_value = 10000.0  # Default starting value
        self.trade_history = []
    
    def calculate_position_size(self, signal_confidence: float, 
                               current_price: float,
                               stop_loss: float) -> float:
        """
        Calculate optimal position size based on risk and confidence
        
        Args:
            signal_confidence: Confidence score 0-100
            current_price: Current market price
            stop_loss: Stop-loss price
            
        Returns:
            Position size in base currency
        """
        # Calculate risk amount
        risk_amount = self.total_portfolio_value * self.params.max_risk_per_trade
        
        # Adjust based on confidence (higher confidence = larger position)
        confidence_multiplier = signal_confidence / 100
        adjusted_risk = risk_amount * confidence_multiplier
        
        # Calculate price risk
        price_risk = abs(current_price - stop_loss)
        risk_pct = price_risk / current_price
        
        # Position size = Risk Amount / Price Risk
        if risk_pct > 0:
            position_value = adjusted_risk / risk_pct
        else:
            position_value = self.total_portfolio_value * 0.01
        
        # Apply maximum position size constraint
        max_position_value = self.total_portfolio_value * self.params.max_position_size
        position_value = min(position_value, max_position_value)
        
        # Calculate quantity
        quantity = position_value / current_price
        
        return quantity
    
    def calculate_dynamic_stops(self, entry_price: float, 
                               signal_type: str,
                               atr: Optional[float] = None) -> Tuple[float, float]:
        """
        Calculate dynamic stop-loss and take-profit levels
        
        Args:
            entry_price: Entry price
            signal_type: 'BUY' or 'SELL'
            atr: Average True Range (optional)
            
        Returns:
            Tuple of (stop_loss, take_profit)
        """
        if atr:
            # ATR-based stops (more dynamic)
            stop_distance = atr * 2.0
            take_profit_distance = atr * 3.0
        else:
            # Percentage-based stops
            stop_distance = entry_price * self.params.stop_loss_pct
            take_profit_distance = entry_price * self.params.take_profit_pct
        
        if signal_type == 'BUY':
            stop_loss = entry_price - stop_distance
            take_profit = entry_price + take_profit_distance
        else:  # SELL
            stop_loss = entry_price + stop_distance
            take_profit = entry_price - take_profit_distance
        
        return stop_loss, take_profit
    
    def update_trailing_stop(self, pair: str, current_price: float) -> Optional[float]:
        """
        Update trailing stop-loss for active position
        
        Args:
            pair: Trading pair
            current_price: Current market price
            
        Returns:
            New stop-loss level or None
        """
        if pair not in self.active_positions:
            return None
        
        if not self.params.trailing_stop_enabled:
            return self.active_positions[pair]['stop_loss']
        
        position = self.active_positions[pair]
        entry_price = position['entry_price']
        current_stop = position['stop_loss']
        signal_type = position['signal_type']
        
        if signal_type == 'BUY':
            # For long positions
            profit_pct = (current_price - entry_price) / entry_price
            
            if profit_pct > 0.02:  # If in profit by 2%
                # Calculate new trailing stop
                trailing_stop = current_price * (1 - self.params.trailing_stop_pct)
                
                # Only move stop up, never down
                if trailing_stop > current_stop:
                    self.active_positions[pair]['stop_loss'] = trailing_stop
                    return trailing_stop
        else:  # SELL
            # For short positions
            profit_pct = (entry_price - current_price) / entry_price
            
            if profit_pct > 0.02:
                # Calculate new trailing stop
                trailing_stop = current_price * (1 + self.params.trailing_stop_pct)
                
                # Only move stop down, never up
                if trailing_stop < current_stop:
                    self.active_positions[pair]['stop_loss'] = trailing_stop
                    return trailing_stop
        
        return current_stop
    
    def check_portfolio_risk(self) -> Dict:
        """
        Check total portfolio risk exposure
        
        Returns:
            Dict with risk metrics
        """
        total_risk = 0.0
        position_count = len(self.active_positions)
        
        for pair, position in self.active_positions.items():
            position_value = position['quantity'] * position['current_price']
            stop_loss_risk = abs(position['current_price'] - position['stop_loss'])
            position_risk = (stop_loss_risk / position['current_price']) * position_value
            total_risk += position_risk
        
        risk_pct = total_risk / self.total_portfolio_value if self.total_portfolio_value > 0 else 0
        
        return {
            'total_risk': total_risk,
            'risk_percentage': risk_pct,
            'position_count': position_count,
            'risk_limit': self.params.max_portfolio_risk,
            'available_risk': max(0, self.params.max_portfolio_risk - risk_pct),
            'is_risk_exceeded': risk_pct > self.params.max_portfolio_risk
        }
    
    def can_open_position(self, new_position_risk: float) -> Tuple[bool, str]:
        """
        Check if new position can be opened based on risk limits
        
        Args:
            new_position_risk: Risk amount for new position
            
        Returns:
            Tuple of (can_open, reason)
        """
        portfolio_risk = self.check_portfolio_risk()
        
        if portfolio_risk['is_risk_exceeded']:
            return False, "Portfolio risk limit exceeded"
        
        new_total_risk = portfolio_risk['risk_percentage'] + (new_position_risk / self.total_portfolio_value)
        
        if new_total_risk > self.params.max_portfolio_risk:
            return False, f"New position would exceed risk limit ({new_total_risk:.2%} > {self.params.max_portfolio_risk:.2%})"
        
        return True, "OK"
    
    def add_position(self, pair: str, signal_type: str, entry_price: float,
                    quantity: float, stop_loss: float, take_profit: float) -> None:
        """Add a new position to tracking"""
        self.active_positions[pair] = {
            'signal_type': signal_type,
            'entry_price': entry_price,
            'current_price': entry_price,
            'quantity': quantity,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'timestamp': datetime.now(),
            'pnl': 0.0,
            'pnl_pct': 0.0
        }
    
    def update_position(self, pair: str, current_price: float) -> Dict:
        """Update position with current price and calculate P&L"""
        if pair not in self.active_positions:
            return {}
        
        position = self.active_positions[pair]
        position['current_price'] = current_price
        
        if position['signal_type'] == 'BUY':
            pnl = (current_price - position['entry_price']) * position['quantity']
            pnl_pct = (current_price - position['entry_price']) / position['entry_price']
        else:  # SELL
            pnl = (position['entry_price'] - current_price) * position['quantity']
            pnl_pct = (position['entry_price'] - current_price) / position['entry_price']
        
        position['pnl'] = pnl
        position['pnl_pct'] = pnl_pct
        
        # Update trailing stop
        self.update_trailing_stop(pair, current_price)
        
        return position
    
    def should_close_position(self, pair: str, current_price: float) -> Tuple[bool, str]:
        """
        Check if position should be closed based on stop-loss or take-profit
        
        Returns:
            Tuple of (should_close, reason)
        """
        if pair not in self.active_positions:
            return False, "Position not found"
        
        position = self.active_positions[pair]
        
        if position['signal_type'] == 'BUY':
            if current_price <= position['stop_loss']:
                return True, "Stop-loss hit"
            if current_price >= position['take_profit']:
                return True, "Take-profit reached"
        else:  # SELL
            if current_price >= position['stop_loss']:
                return True, "Stop-loss hit"
            if current_price <= position['take_profit']:
                return True, "Take-profit reached"
        
        return False, "Within limits"
    
    def close_position(self, pair: str, close_price: float, reason: str = "Manual") -> Dict:
        """Close a position and record trade"""
        if pair not in self.active_positions:
            return {}
        
        position = self.active_positions[pair]
        
        if position['signal_type'] == 'BUY':
            pnl = (close_price - position['entry_price']) * position['quantity']
            pnl_pct = (close_price - position['entry_price']) / position['entry_price']
        else:
            pnl = (position['entry_price'] - close_price) * position['quantity']
            pnl_pct = (position['entry_price'] - close_price) / position['entry_price']
        
        trade_record = {
            'pair': pair,
            'signal_type': position['signal_type'],
            'entry_price': position['entry_price'],
            'close_price': close_price,
            'quantity': position['quantity'],
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'entry_time': position['timestamp'],
            'close_time': datetime.now(),
            'close_reason': reason
        }
        
        self.trade_history.append(trade_record)
        self.total_portfolio_value += pnl
        
        del self.active_positions[pair]
        
        return trade_record
    
    def get_performance_metrics(self) -> Dict:
        """Calculate performance metrics from trade history"""
        if not self.trade_history:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'total_pnl': 0,
                'total_return': 0
            }
        
        wins = [t['pnl'] for t in self.trade_history if t['pnl'] > 0]
        losses = [t['pnl'] for t in self.trade_history if t['pnl'] <= 0]
        
        total_trades = len(self.trade_history)
        win_count = len(wins)
        loss_count = len(losses)
        
        win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
        avg_win = np.mean(wins) if wins else 0
        avg_loss = abs(np.mean(losses)) if losses else 0
        
        total_wins = sum(wins) if wins else 0
        total_losses = abs(sum(losses)) if losses else 1
        profit_factor = total_wins / total_losses if total_losses > 0 else 0
        
        total_pnl = sum([t['pnl'] for t in self.trade_history])
        total_return = (total_pnl / 10000) * 100  # Percentage return
        
        return {
            'total_trades': total_trades,
            'wins': win_count,
            'losses': loss_count,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'total_pnl': total_pnl,
            'total_return': total_return,
            'current_portfolio_value': self.total_portfolio_value
        }
