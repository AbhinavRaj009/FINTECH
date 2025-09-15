from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class StockData(Base):
    """Store daily stock market data from Alpha Vantage"""
    __tablename__ = "stock_data"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)
    adjusted_close = Column(Float, nullable=False)
    dividend_amount = Column(Float, default=0.0)
    split_coefficient = Column(Float, default=1.0)
    created_at = Column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<StockData(symbol={self.symbol}, date={self.date}, close={self.close_price})>"

class MarketIndicators(Base):
    """Store market indicators and economic data"""
    __tablename__ = "market_indicators"
    
    id = Column(Integer, primary_key=True, index=True)
    indicator_name = Column(String(100), nullable=False)
    date = Column(DateTime, nullable=False, index=True)
    value = Column(Float, nullable=False)
    unit = Column(String(20))
    source = Column(String(50), default="alpha_vantage")
    created_at = Column(DateTime, default=func.now())

class LLMInsights(Base):
    """Store daily LLM-generated insights and recommendations"""
    __tablename__ = "llm_insights"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, index=True)
    market_summary = Column(Text, nullable=False)
    technical_analysis = Column(Text, nullable=False)
    fundamental_analysis = Column(Text, nullable=False)
    sector_performance = Column(Text, nullable=False)
    growth_catalysts = Column(Text, nullable=False)
    risk_analysis = Column(Text, nullable=False)
    investment_strategy = Column(Text, nullable=False)
    
    # Quantitative metrics
    confidence_score = Column(Float, default=0.0)  # 0-100
    risk_rating = Column(Float, default=5.0)      # 1-10
    growth_potential = Column(Float, default=5.0)  # 1-10
    market_sentiment = Column(Float, default=0.0)  # -5 to +5
    
    # Technical and fundamental metrics
    technical_indicators = Column(JSON)  # Store moving averages, RSI, MACD etc.
    fundamental_metrics = Column(JSON)   # Store key ratios and metrics
    
    data_points_analyzed = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())

class APILog(Base):
    """Log API calls and errors for monitoring"""
    __tablename__ = "api_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    api_name = Column(String(50), nullable=False)
    endpoint = Column(String(200))
    status_code = Column(Integer)
    response_time_ms = Column(Integer)
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())

class BusinessMetrics(Base):
    """Store business and financial metrics for companies"""
    __tablename__ = "business_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    
    # Market metrics
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    dividend_yield = Column(Float)
    eps = Column(Float)
    
    # Financial performance
    revenue_per_share = Column(Float)
    profit_margin = Column(Float)
    operating_margin = Column(Float)
    return_on_assets = Column(Float)
    return_on_equity = Column(Float)
    revenue_ttm = Column(Float)
    gross_profit_ttm = Column(Float)
    diluted_eps_ttm = Column(Float)
    
    # Growth metrics
    quarterly_earnings_growth_yoy = Column(Float)
    quarterly_revenue_growth_yoy = Column(Float)
    
    # Valuation metrics
    analyst_target_price = Column(Float)
    trailing_pe = Column(Float)
    forward_pe = Column(Float)
    price_to_sales_ttm = Column(Float)
    price_to_book = Column(Float)
    ev_to_revenue = Column(Float)
    ev_to_ebitda = Column(Float)
    
    # Technical indicators
    beta = Column(Float)
    week_high_52 = Column(Float)
    week_low_52 = Column(Float)
    day_moving_average_50 = Column(Float)
    day_moving_average_200 = Column(Float)
    
    # Share statistics
    shares_outstanding = Column(Float)
    shares_float = Column(Float)
    shares_short = Column(Float)
    shares_short_prior_month = Column(Float)
    short_ratio = Column(Float)
    short_percent_outstanding = Column(Float)
    short_percent_float = Column(Float)
    percent_insiders = Column(Float)
    percent_institutions = Column(Float)
    
    # Dividend information
    forward_annual_dividend_rate = Column(Float)
    forward_annual_dividend_yield = Column(Float)
    payout_ratio = Column(Float)
    dividend_date = Column(String(20))
    ex_dividend_date = Column(String(20))
    
    # Split information
    last_split_factor = Column(String(20))
    last_split_date = Column(String(20))
    
    # Raw data storage
    raw_data = Column(Text)  # JSON string of all data
    
    created_at = Column(DateTime, default=func.now())
    
    def __repr__(self):
        return f"<BusinessMetrics(symbol={self.symbol}, date={self.date}, market_cap={self.market_cap})>"


