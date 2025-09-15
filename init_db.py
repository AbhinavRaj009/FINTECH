from database import SessionLocal
from models import StockData, BusinessMetrics
from datetime import datetime, timedelta
import random

def init_test_data():
    """Initialize the database with test data"""
    db = SessionLocal()
    
    try:
        # Add test stock data for the last 7 days
        symbols = ['AAPL', 'MSFT', 'GOOGL']
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=7)
        
        # Base prices for each symbol
        base_prices = {
            'AAPL': 175.0,
            'MSFT': 325.0,
            'GOOGL': 135.0
        }
        
        print("Adding test stock data...")
        
        # Generate stock data
        for symbol in symbols:
            base_price = base_prices[symbol]
            current_date = start_date
            
            while current_date <= end_date:
                # Generate realistic price movements
                daily_volatility = random.uniform(-0.02, 0.02)  # 2% daily volatility
                open_price = base_price * (1 + daily_volatility)
                close_price = open_price * (1 + random.uniform(-0.01, 0.01))
                high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.01))
                low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.01))
                volume = int(random.uniform(5000000, 15000000))
                
                stock_data = StockData(
                    symbol=symbol,
                    date=current_date,
                    open_price=open_price,
                    high_price=high_price,
                    low_price=low_price,
                    close_price=close_price,
                    volume=volume,
                    adjusted_close=close_price,
                    dividend_amount=0.0,
                    split_coefficient=1.0
                )
                
                db.add(stock_data)
                base_price = close_price  # Use close as next day's base
                current_date += timedelta(days=1)
                
            print(f"Added stock data for {symbol}")
        
        # Add test business metrics
        print("\nAdding test business metrics...")
        
        business_metrics = {
            'AAPL': {
                'market_cap': 3000000000000.0,  # 3T
                'pe_ratio': 28.5,
                'dividend_yield': 0.5,
                'eps': 6.15,
                'revenue_ttm': 394500000000.0,  # 394.5B
                'profit_margin': 0.25,
            },
            'MSFT': {
                'market_cap': 2800000000000.0,  # 2.8T
                'pe_ratio': 32.1,
                'dividend_yield': 0.8,
                'eps': 10.12,
                'revenue_ttm': 211900000000.0,  # 211.9B
                'profit_margin': 0.37,
            },
            'GOOGL': {
                'market_cap': 1800000000000.0,  # 1.8T
                'pe_ratio': 25.8,
                'dividend_yield': 0.0,
                'eps': 5.80,
                'revenue_ttm': 307400000000.0,  # 307.4B
                'profit_margin': 0.28,
            }
        }
        
        for symbol, metrics in business_metrics.items():
            bm = BusinessMetrics(
                symbol=symbol,
                date=end_date,
                market_cap=metrics['market_cap'],
                pe_ratio=metrics['pe_ratio'],
                dividend_yield=metrics['dividend_yield'],
                eps=metrics['eps'],
                revenue_ttm=metrics['revenue_ttm'],
                profit_margin=metrics['profit_margin']
            )
            db.add(bm)
            print(f"Added business metrics for {symbol}")
            
        db.commit()
        print("\n✅ Test data initialization complete!")
        
    except Exception as e:
        print(f"\n❌ Error initializing test data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_test_data()
