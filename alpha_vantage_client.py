import requests
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os
import json
from database import SessionLocal
from models import StockData, MarketIndicators, APILog, BusinessMetrics

logger = logging.getLogger(__name__)

class AlphaVantageClient:
    """Client for Alpha Vantage API with rate limiting and error handling"""
    
    def __init__(self, api_key: str = "GYIZSNRIS9PYPPKC", proxies: Dict = None):
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"
        self.rate_limit_delay = 15  # Delay between requests
        self.max_retries = 3       # Maximum number of retries per request
        self.daily_limit = 25      # Free tier daily limit
        self.proxies = proxies if proxies else {}
        self._load_api_call_count()
        
    def _load_api_call_count(self):
        """Load API call count from database"""
        db = SessionLocal()
        try:
            today = datetime.now().date()
            calls_today = db.query(APILog).filter(
                APILog.created_at >= today
            ).count()
            self.calls_today = calls_today
        except Exception as e:
            logger.error(f"Error loading API call count: {e}")
            self.calls_today = 0
        finally:
            db.close()
        
    def _make_request(self, params: Dict, retries: int = 3) -> Optional[Dict]:
        """Make API request with rate limiting and error handling"""
        # Check if we've hit the daily limit
        if self.calls_today >= self.daily_limit:
            logger.warning("Daily API call limit reached. Skipping request.")
            return None
            
        for attempt in range(retries):
            start_time = time.time()
            
            try:
                params['apikey'] = self.api_key
                response = requests.get(self.base_url, params=params, proxies=self.proxies, timeout=30)
                response_time = int((time.time() - start_time) * 1000)
                
                # Increment and log API call
                self.calls_today += 1
                self._log_api_call(
                    endpoint=params.get('function', 'unknown'),
                    status_code=response.status_code,
                    response_time=response_time,
                    success=response.status_code == 200
                )
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        logger.debug(f"API Response: {json.dumps(data, indent=2)}")
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse JSON response: {e}")
                        logger.debug(f"Raw response: {response.text}")
                        if attempt < retries - 1:
                            time.sleep(self.rate_limit_delay)
                            continue
                        return None
                    
                    # Check for API errors
                    if 'Error Message' in data:
                        logger.error(f"API Error: {data['Error Message']}")
                        if 'Invalid API call' in data['Error Message']:
                            return None  # Don't retry invalid API calls
                        if attempt < retries - 1:
                            time.sleep(self.rate_limit_delay)
                            continue
                        return None
                        
                    # Handle rate limiting
                    if 'Note' in data:
                        note = data['Note']
                        logger.warning(f"API Rate Limit: {note}")
                        
                        if 'Thank you for using Alpha Vantage!' in note:
                            # This is just the standard message, not an error
                            return data
                            
                        # If we hit the rate limit, wait and retry
                        wait_time = 60 if 'per minute' in note else 300
                        if attempt < retries - 1:
                            logger.info(f"Rate limited. Waiting {wait_time} seconds...")
                            time.sleep(wait_time)
                            continue
                        return None
                        
                    return data
                    
                elif response.status_code == 429:  # Too Many Requests
                    if attempt < retries - 1:
                        logger.warning("Rate limit exceeded. Waiting before retry...")
                        time.sleep(60)
                        continue
                    return None
                    
                else:
                    logger.error(f"HTTP Error: {response.status_code}")
                    if attempt < retries - 1:
                        time.sleep(self.rate_limit_delay)
                        continue
                    return None
                    
            except Exception as e:
                logger.error(f"Request failed: {e}")
                self._log_api_call(
                    endpoint=params.get('function', 'unknown'),
                    status_code=0,
                    response_time=int((time.time() - start_time) * 1000),
                    success=False,
                    error_message=str(e)
                )
                if attempt < retries - 1:
                    time.sleep(self.rate_limit_delay)
                    continue
                return None
        
        return None  # All retries failed
    
    def _log_api_call(self, endpoint: str, status_code: int, response_time: int, 
                     success: bool, error_message: str = None):
        """Log API call to database"""
        try:
            db = SessionLocal()
            log_entry = APILog(
                api_name="alpha_vantage",
                endpoint=endpoint,
                status_code=status_code,
                response_time_ms=response_time,
                success=success,
                error_message=error_message
            )
            db.add(log_entry)
            db.commit()
            db.close()
        except Exception as e:
            logger.error(f"Failed to log API call: {e}")
    
    def get_daily_stock_data(self, symbol: str, outputsize: str = "compact") -> Optional[Dict]:
        """Get daily stock data for a symbol"""
        from database import SessionLocal
        from models import StockData
        from datetime import datetime, timedelta
        
        # First check if we already have today's data in the database
        db = SessionLocal()
        try:
            today = datetime.now().date()
            recent_data = db.query(StockData).filter(
                StockData.symbol == symbol,
                StockData.date >= today - timedelta(days=1)
            ).order_by(StockData.date.desc()).first()
            
            if recent_data:
                logger.info(f"Using cached data for {symbol} from {recent_data.date}")
                return {
                    recent_data.date.strftime('%Y-%m-%d'): {
                        '1. open': str(recent_data.open_price),
                        '2. high': str(recent_data.high_price),
                        '3. low': str(recent_data.low_price),
                        '4. close': str(recent_data.close_price),
                        '5. volume': str(recent_data.volume)
                    }
                }
        except Exception as e:
            logger.error(f"Error checking cached data for {symbol}: {e}")
        finally:
            db.close()
        
        # If no cached data, check API rate limit
        if self.calls_today >= self.daily_limit:
            logger.warning("Daily API call limit reached. Using most recent cached data.")
            return None
        
        # Make API request
        params = {
            'function': 'TIME_SERIES_DAILY',
            'symbol': symbol,
            'outputsize': outputsize,
            'apikey': self.api_key
        }
        
        logger.info(f"Fetching daily data for {symbol}")
        
        try:
            response = requests.get(self.base_url, params=params, proxies=self.proxies)
            data = response.json()
            
            # Log the complete response for debugging
            logger.info(f"Complete API response for {symbol}: {data}")
            
            if 'Error Message' in data:
                logger.error(f"API Error for {symbol}: {data['Error Message']}")
                return None
                
            if 'Time Series (Daily)' in data:
                time.sleep(self.rate_limit_delay)
                return data['Time Series (Daily)']
            elif 'Note' in data:
                logger.warning(f"Rate limit message: {data['Note']}")
                time.sleep(60)  # Wait longer if we hit rate limit
                return None
            elif 'Information' in data:
                logger.warning(f"API Information: {data['Information']}")
                # Try to use most recent cached data if API is rate limited
                try:
                    db = SessionLocal()
                    cached = db.query(StockData).filter(
                        StockData.symbol == symbol
                    ).order_by(StockData.date.desc()).first()
                    if cached:
                        return {
                            cached.date.strftime('%Y-%m-%d'): {
                                '1. open': str(cached.open_price),
                                '2. high': str(cached.high_price),
                                '3. low': str(cached.low_price),
                                '4. close': str(cached.close_price),
                                '5. volume': str(cached.volume)
                            }
                        }
                finally:
                    db.close()
                return None
            else:
                logger.error(f"Unexpected API response format. Response: {data}")
                return None
                
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    def get_market_indicators(self) -> Dict[str, Optional[Dict]]:
        """Get key market indicators"""
        indicators = {}
        
        # Get economic indicators
        params = {
            'function': 'ECONOMIC_INDICATOR',
            'indicator': 'GDP',
            'interval': 'quarterly'
        }
        
        logger.info("Fetching GDP data")
        gdp_data = self._make_request(params)
        if gdp_data and 'data' in gdp_data:
            indicators['gdp'] = gdp_data['data']
        
        # Get unemployment rate
        params = {
            'function': 'ECONOMIC_INDICATOR',
            'indicator': 'UNEMPLOYMENT',
            'interval': 'monthly'
        }
        
        logger.info("Fetching unemployment data")
        unemployment_data = self._make_request(params)
        if unemployment_data and 'data' in unemployment_data:
            indicators['unemployment'] = unemployment_data['data']
            
        time.sleep(self.rate_limit_delay)
        return indicators
    
    def get_business_metrics(self, symbol: str) -> Optional[Dict]:
        """Get business metrics for a company"""
        from database import SessionLocal
        from models import BusinessMetrics
        from datetime import datetime, timedelta
        
        # First check if we have recent business metrics
        db = SessionLocal()
        try:
            today = datetime.now().date()
            recent_metrics = db.query(BusinessMetrics).filter(
                BusinessMetrics.symbol == symbol,
                BusinessMetrics.date >= today - timedelta(days=1)
            ).first()
            
            if recent_metrics and recent_metrics.raw_data:
                logger.info(f"Using cached business metrics for {symbol} from {recent_metrics.date}")
                return json.loads(recent_metrics.raw_data)
        except Exception as e:
            logger.error(f"Error checking cached business metrics for {symbol}: {e}")
        finally:
            db.close()
        
        # If no cached data and we're at API limit, try to use older cached data
        if self.calls_today >= self.daily_limit:
            logger.warning("Daily API call limit reached. Using most recent cached business metrics.")
            db = SessionLocal()
            try:
                metrics = db.query(BusinessMetrics).filter(
                    BusinessMetrics.symbol == symbol
                ).order_by(BusinessMetrics.date.desc()).first()
                
                if metrics and metrics.raw_data:
                    return json.loads(metrics.raw_data)
                return None
            finally:
                db.close()
        
        # If we can make API calls, get fresh data
        # Get company overview (most important)
        params = {
            'function': 'OVERVIEW',
            'symbol': symbol
        }
        
        logger.info(f"Fetching business metrics for {symbol}")
        overview_data = self._make_request(params)
        
        if not overview_data:
            # Try to use cached data if API call fails
            db = SessionLocal()
            try:
                metrics = db.query(BusinessMetrics).filter(
                    BusinessMetrics.symbol == symbol
                ).order_by(BusinessMetrics.date.desc()).first()
                
                if metrics and metrics.raw_data:
                    return json.loads(metrics.raw_data)
                return None
            finally:
                db.close()
        
        # Only fetch additional data if we haven't hit the rate limit
        business_data = {
            'overview': overview_data,
            'income_statement': [],
            'balance_sheet': [],
            'cash_flow': []
        }
        
        if self.calls_today < self.daily_limit:
            # Get income statement
            params = {
                'function': 'INCOME_STATEMENT',
                'symbol': symbol
            }
            income_data = self._make_request(params)
            if income_data:
                business_data['income_statement'] = income_data.get('annualReports', [])
        
        if self.calls_today < self.daily_limit:
            # Get balance sheet
            params = {
                'function': 'BALANCE_SHEET',
                'symbol': symbol
            }
            balance_data = self._make_request(params)
            if balance_data:
                business_data['balance_sheet'] = balance_data.get('annualReports', [])
        
        if self.calls_today < self.daily_limit:
            # Get cash flow
            params = {
                'function': 'CASH_FLOW',
                'symbol': symbol
            }
            cash_flow_data = self._make_request(params)
            if cash_flow_data:
                business_data['cash_flow'] = cash_flow_data.get('annualReports', [])
        
        time.sleep(self.rate_limit_delay)
        return business_data
        
    def get_latest_market_data(self) -> Dict:
        """Get latest market data for analysis"""
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Get stock data for tracked symbols
        stocks = {}
        for symbol in ['SPY', 'QQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN']:
            daily_data = self.get_daily_stock_data(symbol)
            if daily_data and yesterday in daily_data:
                data = daily_data[yesterday]
                prev_day = list(daily_data.keys())[1] if len(daily_data) > 1 else None
                prev_close = float(daily_data[prev_day]['4. close']) if prev_day else 0
                
                close = float(data['4. close'])
                change = ((close - prev_close) / prev_close * 100) if prev_close > 0 else 0
                
                stocks[symbol] = {
                    'open': float(data['1. open']),
                    'high': float(data['2. high']),
                    'low': float(data['3. low']),
                    'close': close,
                    'volume': int(data['6. volume']),
                    'change': change
                }
        
        # Get business metrics for key companies
        business_metrics = {}
        for symbol in ['AAPL', 'MSFT', 'GOOGL', 'AMZN']:
            metrics = self.get_business_metrics(symbol)
            if metrics:
                business_metrics[symbol] = metrics
        
        # Get market indicators
        indicators = self.get_market_indicators()
        
        # Combine all data
        market_data = {
            'date': yesterday,
            'stocks': stocks,
            'business_metrics': business_metrics,
            'market_indicators': indicators
        }
        
        return market_data
    
    def store_business_metrics(self, symbol: str, data: Dict) -> int:
        """Store business metrics in database"""
        try:
            db = SessionLocal()
            count = 0
            
            # Extract key metrics from overview
            overview = data.get('overview', {})
            if overview:
                date_str = datetime.now().strftime('%Y-%m-%d')
                
                def safe_float(value, default=0.0):
                    try:
                        if value is None or value == 'None' or value == '':
                            return default
                        return float(value)
                    except (ValueError, TypeError):
                        return default

                metrics = BusinessMetrics(
                    symbol=symbol,
                    date=datetime.strptime(date_str, '%Y-%m-%d'),
                    market_cap=safe_float(overview.get('MarketCapitalization')),
                    pe_ratio=safe_float(overview.get('PERatio')),
                    dividend_yield=safe_float(overview.get('DividendYield')),
                    eps=safe_float(overview.get('EPS')),
                    revenue_per_share=safe_float(overview.get('RevenuePerShareTTM')),
                    profit_margin=safe_float(overview.get('ProfitMargin')),
                    operating_margin=safe_float(overview.get('OperatingMarginTTM')),
                    return_on_assets=safe_float(overview.get('ReturnOnAssetsTTM')),
                    return_on_equity=safe_float(overview.get('ReturnOnEquityTTM')),
                    revenue_ttm=safe_float(overview.get('RevenueTTM')),
                    gross_profit_ttm=safe_float(overview.get('GrossProfitTTM')),
                    diluted_eps_ttm=safe_float(overview.get('DilutedEPSTTM')),
                    quarterly_earnings_growth_yoy=safe_float(overview.get('QuarterlyEarningsGrowthYOY')),
                    quarterly_revenue_growth_yoy=safe_float(overview.get('QuarterlyRevenueGrowthYOY')),
                    analyst_target_price=safe_float(overview.get('AnalystTargetPrice')),
                    trailing_pe=safe_float(overview.get('TrailingPE')),
                    forward_pe=safe_float(overview.get('ForwardPE')),
                    price_to_sales_ttm=safe_float(overview.get('PriceToSalesRatioTTM')),
                    price_to_book=safe_float(overview.get('PriceToBookRatio')),
                    ev_to_revenue=safe_float(overview.get('EVToRevenue')),
                    ev_to_ebitda=safe_float(overview.get('EVToEBITDA')),
                    beta=safe_float(overview.get('Beta')),
                    week_high_52=safe_float(overview.get('52WeekHigh')),
                    week_low_52=safe_float(overview.get('52WeekLow')),
                    day_moving_average_50=safe_float(overview.get('50DayMovingAverage')),
                    day_moving_average_200=safe_float(overview.get('200DayMovingAverage')),
                    shares_outstanding=safe_float(overview.get('SharesOutstanding')),
                    shares_float=safe_float(overview.get('SharesFloat')),
                    shares_short=safe_float(overview.get('SharesShort')),
                    shares_short_prior_month=safe_float(overview.get('SharesShortPriorMonth')),
                    short_ratio=safe_float(overview.get('ShortRatio')),
                    short_percent_outstanding=safe_float(overview.get('ShortPercentOutstanding')),
                    short_percent_float=safe_float(overview.get('ShortPercentFloat')),
                    percent_insiders=safe_float(overview.get('PercentInsiders')),
                    percent_institutions=safe_float(overview.get('PercentInstitutions')),
                    forward_annual_dividend_rate=safe_float(overview.get('ForwardAnnualDividendRate')),
                    forward_annual_dividend_yield=safe_float(overview.get('ForwardAnnualDividendYield')),
                    payout_ratio=safe_float(overview.get('PayoutRatio')),
                    dividend_date=overview.get('DividendDate', None),
                    ex_dividend_date=overview.get('ExDividendDate', None),
                    last_split_factor=overview.get('LastSplitFactor', None),
                    last_split_date=overview.get('LastSplitDate', None),
                    raw_data=json.dumps(data)
                )
                
                db.add(metrics)
                db.commit()
                count += 1
            
            db.close()
            return count
            
        except Exception as e:
            logger.error(f"Error storing business metrics for {symbol}: {e}")
            return 0
    
    def store_stock_data(self, symbol: str, data: Dict) -> int:
        """Store stock data in database"""
        db = SessionLocal()
        stored_count = 0
        
        try:
            for date_str, values in data.items():
                # Check if data already exists
                existing = db.query(StockData).filter(
                    StockData.symbol == symbol,
                    StockData.date == datetime.strptime(date_str, '%Y-%m-%d')
                ).first()
                
                if existing:
                    continue
                
                stock_data = StockData(
                    symbol=symbol,
                    date=datetime.strptime(date_str, '%Y-%m-%d'),
                    open_price=float(values['1. open']),
                    high_price=float(values['2. high']),
                    low_price=float(values['3. low']),
                    close_price=float(values['4. close']),
                    volume=int(values['5. volume']),
                    adjusted_close=float(values['4. close']),  # Use regular close as adjusted since it's not provided
                    dividend_amount=0.0,  # These values aren't provided in the API response
                    split_coefficient=1.0  # These values aren't provided in the API response
                )
                
                db.add(stock_data)
                stored_count += 1
            
            db.commit()
            logger.info(f"Stored {stored_count} new records for {symbol}")
            
        except Exception as e:
            logger.error(f"Error storing stock data: {e}")
            db.rollback()
        finally:
            db.close()
        
        return stored_count
    
    def get_latest_market_data(self) -> Dict:
        """Get latest market data for LLM analysis"""
        db = SessionLocal()
        
        try:
            # Get latest stock data for major indices
            latest_date = db.query(StockData.date).order_by(StockData.date.desc()).first()
            if not latest_date:
                return {}
            
            latest_date = latest_date[0]
            
            # Get data for major stocks/indices
            symbols = ['SPY', 'QQQ', 'IWM', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
            market_data = {}
            
            for symbol in symbols:
                stock_data = db.query(StockData).filter(
                    StockData.symbol == symbol,
                    StockData.date == latest_date
                ).first()
                
                if stock_data:
                    market_data[symbol] = {
                        'close': stock_data.close_price,
                        'volume': stock_data.volume,
                        'change': ((stock_data.close_price - stock_data.open_price) / stock_data.open_price) * 100
                    }
            
            return {
                'date': latest_date.strftime('%Y-%m-%d'),
                'stocks': market_data,
                'total_symbols': len(market_data)
            }
            
        except Exception as e:
            logger.error(f"Error getting latest market data: {e}")
            return {}
        finally:
            db.close()
