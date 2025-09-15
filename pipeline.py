import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Optional
from dotenv import load_dotenv
from alpha_vantage_client import AlphaVantageClient
from llm_service import LLMAnalysisService
from database import create_tables, test_connection, SessionLocal
from models import StockData, BusinessMetrics, LLMInsights
from datetime import date
from sqlalchemy import func

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,  # Set to DEBUG to see more detailed logs
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FintechDataPipeline:
    """Main pipeline for fetching data, storing in DB, and generating LLM insights"""
    
    def __init__(self):
        self.alpha_vantage_key = os.getenv("ALPHA_VANTAGE_API_KEY", "GYIZSNRIS9PYPPKC")
        self.openai_key = os.getenv("OPENAI_API_KEY", "default-key")
        
        self.av_client = AlphaVantageClient(self.alpha_vantage_key)
        self.llm_service = LLMAnalysisService(self.openai_key)
        
        # Reduced set of symbols to work within API limits
        self.symbols = [
            'AAPL',  # Apple
            'MSFT',  # Microsoft
            'GOOGL'  # Google
        ]
        
        # Track API calls to stay within limits
        self.daily_api_calls = 0
        self.max_daily_calls = 25  # Free tier limit
    
    def run_daily_pipeline(self):
        """Run the complete daily pipeline"""
        logger.info("Starting daily fintech data pipeline")
        
        try:
            # Reset daily API call counter
            self.daily_api_calls = 0
            
            # Test database connection
            if not test_connection():
                logger.error("Database connection failed")
                return False
            
            # Create tables if they don't exist
            create_tables()
            
            # Step 1: Check for existing data first
            from database import SessionLocal
            from models import StockData, BusinessMetrics
            from datetime import date
            
            db = SessionLocal()
            try:
                today = date.today()
                existing_data = db.query(StockData).filter(
                    StockData.date >= today - timedelta(days=1),
                    StockData.symbol.in_(self.symbols)
                ).all()
                
                if existing_data:
                    logger.info("Using existing stock data from database")
                    total_stored = len(existing_data)
                else:
                    # Only fetch if we don't have today's data and are within limits
                    if self.daily_api_calls < self.max_daily_calls:
                        logger.info("Step 1: Fetching stock data")
                        total_stored = self._fetch_and_store_stock_data()
                        logger.info(f"Stored {total_stored} new stock data records")
                    else:
                        logger.warning("Skipping stock data fetch due to API limits")
                        total_stored = 0
            finally:
                db.close()
            
            # Step 2: Check for existing business metrics
            db = SessionLocal()
            try:
                existing_metrics = db.query(BusinessMetrics).filter(
                    BusinessMetrics.date >= today - timedelta(days=1),
                    BusinessMetrics.symbol.in_(self.symbols)
                ).all()
                
                if existing_metrics:
                    logger.info("Using existing business metrics from database")
                    total_business_metrics = len(existing_metrics)
                else:
                    # Only fetch if we don't have today's metrics and are within limits
                    if self.daily_api_calls < self.max_daily_calls:
                        logger.info("Step 2: Fetching business metrics")
                        total_business_metrics = self._fetch_and_store_business_metrics()
                        logger.info(f"Stored business metrics for {total_business_metrics} companies")
                    else:
                        logger.warning("Skipping business metrics fetch due to API limits")
                        total_business_metrics = 0
            finally:
                db.close()
            
            # Step 3: Get latest market data from database
            logger.info("Step 3: Preparing market data for analysis")
            market_data = self._get_latest_market_data()
            
            if not market_data:
                logger.warning("Pipeline completed but no market data was available for analysis")
                return True

            try:
                # Step 4: Generate LLM insights (if OpenAI API is configured)
                if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "default-key":
                    logger.info("Step 4: Generating LLM insights")
                    insights = self.llm_service.generate_market_insights(market_data)
                    
                    if insights:
                        logger.info("Generated market insights successfully")
                else:
                    logger.info("Skipping LLM insights - OpenAI API key not configured")
                
                logger.info("Daily pipeline completed successfully")
            except Exception as e:
                logger.warning(f"Failed to generate insights: {e}")
                logger.info("Continuing without insights")
            
            return True

        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            return False

    def _get_latest_market_data(self) -> Optional[Dict]:
        """Get latest market data from database"""
        db = SessionLocal()
        try:
            # Get latest date with data
            latest_date = db.query(StockData.date).order_by(StockData.date.desc()).first()
            if not latest_date:
                return None
            
            latest_date = latest_date[0]
            market_data = {
                'date': latest_date.strftime('%Y-%m-%d'),
                'stocks': {},
                'business_metrics': {}
            }
            
            # Get stock data for all symbols
            for symbol in self.symbols:
                stock = db.query(StockData).filter(
                    StockData.symbol == symbol,
                    StockData.date >= latest_date - timedelta(days=7)
                ).order_by(StockData.date.desc()).first()
                
                if stock:
                    market_data['stocks'][symbol] = {
                        'date': stock.date.strftime('%Y-%m-%d'),
                        'open': stock.open_price,
                        'high': stock.high_price,
                        'low': stock.low_price,
                        'close': stock.close_price,
                        'volume': stock.volume,
                        'adjusted_close': stock.adjusted_close if hasattr(stock, 'adjusted_close') else None
                    }
            
            # Get business metrics for all symbols
            for symbol in self.symbols:
                metrics = db.query(BusinessMetrics).filter(
                    BusinessMetrics.symbol == symbol
                ).order_by(BusinessMetrics.date.desc()).first()
                
                if metrics:
                    market_data['business_metrics'][symbol] = {
                        'date': metrics.date.strftime('%Y-%m-%d'),
                        'market_cap': metrics.market_cap,
                        'pe_ratio': metrics.pe_ratio,
                        'dividend_yield': metrics.dividend_yield,
                        'eps': metrics.eps if hasattr(metrics, 'eps') else None,
                        'revenue_ttm': metrics.revenue_ttm,
                        'profit_margin': metrics.profit_margin,
                        'beta': metrics.beta if hasattr(metrics, 'beta') else None,
                        'week_high_52': metrics.week_high_52 if hasattr(metrics, 'week_high_52') else None,
                        'week_low_52': metrics.week_low_52 if hasattr(metrics, 'week_low_52') else None
                    }
            
            return market_data if market_data['stocks'] or market_data['business_metrics'] else None
            
        except Exception as e:
            logger.error(f"Error getting latest market data: {e}")
            return None
        finally:
            db.close()
    
    def _fetch_and_store_stock_data(self) -> int:
        """Fetch and store stock data for all symbols"""
        total_stored = 0
        
        for symbol in self.symbols:
            if self.daily_api_calls >= self.max_daily_calls:
                logger.warning(f"API call limit reached. Skipping remaining symbols.")
                break
            
            try:
                # First check for existing data
                db = SessionLocal()
                try:
                    # Get most recent data from the database
                    old_data = db.query(StockData).filter(
                        StockData.symbol == symbol
                    ).order_by(StockData.date.desc()).first()

                    # Try to get new data from Alpha Vantage if we haven't hit the limit
                    if self.daily_api_calls < self.max_daily_calls:
                        stock_data = self.av_client.get_daily_stock_data(symbol)
                        self.daily_api_calls += 1
                        
                        if stock_data:
                            for date_str, values in stock_data.items():
                                stock_entry = StockData(
                                    symbol=symbol,
                                    date=datetime.strptime(date_str, '%Y-%m-%d').date(),
                                    open_price=float(values['1. open']),
                                    high_price=float(values['2. high']),
                                    low_price=float(values['3. low']),
                                    close_price=float(values['4. close']),
                                    volume=int(values['5. volume'])
                                )
                                db.add(stock_entry)
                            
                            db.commit()
                            total_stored += len(stock_data)
                            logger.info(f"Stored {len(stock_data)} new records for {symbol}")
                        elif old_data:
                            logger.info(f"Using historical data for {symbol} from {old_data.date}")
                            total_stored += 1
                        else:
                            logger.warning(f"No data available for {symbol}")
                    elif old_data:
                        # If we've hit the API limit but have historical data, use that
                        logger.info(f"API limit reached. Using historical data for {symbol} from {old_data.date}")
                        total_stored += 1
                    else:
                        logger.warning(f"API limit reached and no historical data available for {symbol}")
                        
                except Exception as e:
                    logger.error(f"Error processing stock data for {symbol}: {e}")
                    db.rollback()
                finally:
                    db.close()
                        
            except Exception as e:
                logger.error(f"Error fetching data for {symbol}: {e}")
                
        return total_stored
    
    def _fetch_and_store_business_metrics(self) -> int:
        """Fetch and store business metrics for all symbols"""
        total_stored = 0
        
        for symbol in self.symbols:
            if self.daily_api_calls >= self.max_daily_calls:
                logger.warning(f"API call limit reached. Skipping remaining symbols.")
                break
            
            try:
                # First check for existing data
                db = SessionLocal()
                try:
                    # Get most recent data from the database
                    old_metrics = db.query(BusinessMetrics).filter(
                        BusinessMetrics.symbol == symbol
                    ).order_by(BusinessMetrics.date.desc()).first()

                    # Try to get new data from Alpha Vantage if we haven't hit the limit
                    if self.daily_api_calls < self.max_daily_calls:
                        metrics = self.av_client.get_business_metrics(symbol)
                        self.daily_api_calls += 1
                        
                        if metrics and 'overview' in metrics:
                            overview = metrics['overview']
                            business_metrics = BusinessMetrics(
                                symbol=symbol,
                                date=date.today(),
                                market_cap=float(overview.get('MarketCapitalization', 0)),
                                pe_ratio=float(overview.get('PERatio', 0)) if overview.get('PERatio') else None,
                                dividend_yield=float(overview.get('DividendYield', 0)) if overview.get('DividendYield') else None,
                                profit_margin=float(overview.get('ProfitMargin', 0)) if overview.get('ProfitMargin') else None,
                                revenue_ttm=float(overview.get('RevenueTTM', 0)) if overview.get('RevenueTTM') else None
                            )
                            db.add(business_metrics)
                            db.commit()
                            total_stored += 1
                            logger.info(f"Stored new business metrics for {symbol}")
                        elif old_metrics:
                            logger.info(f"Using historical business metrics for {symbol} from {old_metrics.date}")
                            total_stored += 1
                        else:
                            logger.warning(f"No business metrics available for {symbol}")
                    elif old_metrics:
                        # If we've hit the API limit but have historical data, use that
                        logger.info(f"API limit reached. Using historical business metrics for {symbol} from {old_metrics.date}")
                        total_stored += 1
                    else:
                        logger.warning(f"API limit reached and no historical business metrics available for {symbol}")
                        
                except Exception as e:
                    logger.error(f"Error processing business metrics for {symbol}: {e}")
                    db.rollback()
                finally:
                    db.close()
                        
            except Exception as e:
                logger.error(f"Error fetching business metrics for {symbol}: {e}")
                
        return total_stored
    
    def get_latest_insights(self) -> dict:
        """Get the latest insights from the database"""
        from database import SessionLocal
        from models import LLMInsights
        
        db = SessionLocal()
        try:
            latest_insight = db.query(LLMInsights).order_by(LLMInsights.created_at.desc()).first()
            if latest_insight:
                return {
                    'date': latest_insight.created_at.strftime('%Y-%m-%d'),
                    'market_summary': latest_insight.market_summary,
                    'key_insights': latest_insight.key_insights,
                    'business_analysis': latest_insight.business_analysis,
                    'growth_opportunities': latest_insight.growth_opportunities,
                    'competitive_analysis': latest_insight.competitive_analysis,
                    'recommendations': latest_insight.recommendations,
                    'risk_assessment': latest_insight.risk_assessment,
                    'confidence_score': latest_insight.confidence_score,
                    'data_points_analyzed': latest_insight.data_points_analyzed
                }
            return {}
        finally:
            db.close()

def main():
    """Main function to run the pipeline"""
    try:
        print("🚀 Starting fintech data pipeline...")
        pipeline = FintechDataPipeline()
        success = pipeline.run_daily_pipeline()
        
        if success:
            print("✅ Pipeline completed successfully!")
            
            # Get latest insights
            market_data = pipeline._get_latest_market_data()
            if market_data and 'stocks' in market_data:
                print("\n📊 Latest Market Data Summary:")
                for symbol, stock_data in market_data['stocks'].items():
                    metrics = market_data.get('business_metrics', {}).get(symbol, {})
                    
                    print(f"\n{symbol} ({stock_data['date']}):")
                    print(f"  Close: ${stock_data['close']:.2f}")
                    print(f"  Volume: {stock_data['volume']:,}")
                    
                    try:
                        if metrics.get('market_cap'):
                            print(f"  Market Cap: ${float(metrics['market_cap']):,.0f}")
                        if metrics.get('pe_ratio'):
                            print(f"  P/E Ratio: {float(metrics['pe_ratio']):.2f}")
                        if metrics.get('dividend_yield'):
                            print(f"  Dividend Yield: {float(metrics['dividend_yield']):.2f}%")
                    except (TypeError, ValueError) as e:
                        logger.error(f"Error formatting metrics for {symbol}: {e}")
        else:
            print("❌ Pipeline failed!")
            
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}")
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
