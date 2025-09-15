from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from datetime import datetime, timedelta
from pipeline import FintechDataPipeline
import logging
from typing import Dict, Any

app = FastAPI(title="FinTech Analytics Dashboard")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize pipeline and logger
pipeline = FintechDataPipeline()
logger = logging.getLogger(__name__)

def format_market_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Format market data for template rendering"""
    if not data:
        return get_default_market_data()
        
    try:
        stocks = {}
        business_metrics = {}
        
        for symbol, metrics in data.items():
            if not isinstance(metrics, dict):
                # Convert SQLAlchemy model to dict if necessary
                if hasattr(metrics, '__dict__'):
                    metrics = metrics.__dict__
                    metrics.pop('_sa_instance_state', None)
                else:
                    continue
                    
            # Split data into price/volume and business metrics
            try:
                stocks[symbol] = {
                    'close': float(metrics.get('close', 0)),
                    'volume': int(metrics.get('volume', 0)),
                    'change': float(metrics.get('change_percent', 0))
                }
                
                business_metrics[symbol] = {
                    'market_cap': float(metrics.get('market_cap', 0)),
                    'pe_ratio': float(metrics.get('pe_ratio', 0)),
                    'dividend_yield': float(metrics.get('dividend_yield', 0)),
                    'beta': float(metrics.get('beta', 0))
                }
            except (ValueError, TypeError) as e:
                logger.warning(f"Error formatting data for symbol {symbol}: {str(e)}")
                continue
            
        if not stocks:
            logger.warning("No valid stock data found after formatting")
            return get_default_market_data()
            
        return {'stocks': stocks, 'business_metrics': business_metrics}
    except Exception as e:
        logger.error(f"Error formatting market data: {str(e)}")
        return get_default_market_data()

def get_default_insights():
    """Return default insights structure when data is unavailable"""
    return {
        'market_summary': 'No market summary available',
        'technical_analysis': 'No technical analysis available',
        'fundamental_analysis': 'No fundamental analysis available',
        'growth_catalysts': 'No growth catalysts identified',
        'investment_strategy': 'No investment strategy available',
        'risk_analysis': 'No risk analysis available',
        'confidence_score': 0,
        'risk_rating': 0,
        'growth_potential': 0
    }

def get_default_market_data():
    """Return default market data structure when data is unavailable"""
    return {
        'stocks': {},
        'business_metrics': {}
    }

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    try:
        # Get latest market data
        try:
            raw_market_data = pipeline._get_latest_market_data()
            if raw_market_data:
                market_data = format_market_data(raw_market_data)
            else:
                market_data = get_default_market_data()
                logger.warning("No market data available")
        except Exception as e:
            logger.error(f"Error fetching market data: {str(e)}")
            market_data = get_default_market_data()
        
        # Get latest insights
        try:
            insights_data = pipeline.get_latest_insights()
            if insights_data:
                # Convert SQLAlchemy model to dict if necessary
                if hasattr(insights_data, '__dict__'):
                    insights = insights_data.__dict__
                    insights.pop('_sa_instance_state', None)
                else:
                    insights = insights_data
            else:
                insights = get_default_insights()
                logger.warning("No insights available")
        except Exception as e:
            logger.error(f"Error fetching insights: {str(e)}")
            insights = get_default_insights()
        
        # Ensure all required fields are present
        default_insights = get_default_insights()
        for key, default_value in default_insights.items():
            insights.setdefault(key, default_value)
        
        return templates.TemplateResponse(
            "index.html", 
            {
                "request": request,
                "market_data": market_data,
                "insights": insights,
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "error": None
            }
        )
    except Exception as e:
        logger.error(f"Error rendering dashboard: {str(e)}")
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "market_data": get_default_market_data(),
                "insights": get_default_insights(),
                "last_updated": "Error loading data",
                "error": "Unable to load data. Please try again later."
            }
        )

@app.post("/refresh")
async def refresh_data():
    """Manually trigger pipeline to fetch new data"""
    try:
        success = pipeline.run_daily_pipeline()
        if not success:
            raise HTTPException(status_code=500, detail="Pipeline run failed")
        return {"success": True, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    except Exception as e:
        logger.error(f"Error refreshing data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/market_data")
async def get_market_data():
    """Get latest market data"""
    try:
        raw_data = pipeline._get_latest_market_data()
        return format_market_data(raw_data)
    except Exception as e:
        logger.error(f"Error fetching market data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/insights")
async def get_insights():
    """Get latest AI insights"""
    try:
        return pipeline.get_latest_insights()
    except Exception as e:
        logger.error(f"Error fetching insights: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with a JSON response"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions with a JSON response"""
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )

if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(app, host="0.0.0.0", port=8000)
