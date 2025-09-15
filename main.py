from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import get_db, test_connection
from models import StockData, LLMInsights, APILog
from pipeline import FintechDataPipeline
from datetime import datetime, timedelta
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Fintech Data Pipeline API",
    description="API for fintech data analysis and LLM insights",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Fintech Data Pipeline API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "latest_insights": "/insights/latest",
            "stock_data": "/stocks/{symbol}",
            "business_metrics": "/business/{symbol}",
            "run_pipeline": "/pipeline/run",
            "api_logs": "/logs/api"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_status = test_connection()
    return {
        "status": "healthy" if db_status else "unhealthy",
        "database": "connected" if db_status else "disconnected",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/insights/latest")
async def get_latest_insights(db: Session = Depends(get_db)):
    """Get the latest LLM insights"""
    try:
        latest_insight = db.query(LLMInsights).order_by(LLMInsights.created_at.desc()).first()
        
        if not latest_insight:
            raise HTTPException(status_code=404, detail="No insights found")
        
        return {
            "date": latest_insight.created_at.strftime('%Y-%m-%d'),
            "market_summary": latest_insight.market_summary,
            "key_insights": latest_insight.key_insights,
            "business_analysis": latest_insight.business_analysis,
            "growth_opportunities": latest_insight.growth_opportunities,
            "competitive_analysis": latest_insight.competitive_analysis,
            "recommendations": latest_insight.recommendations,
            "risk_assessment": latest_insight.risk_assessment,
            "confidence_score": latest_insight.confidence_score,
            "data_points_analyzed": latest_insight.data_points_analyzed,
            "created_at": latest_insight.created_at.isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching latest insights: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/insights/history")
async def get_insights_history(limit: int = 10, db: Session = Depends(get_db)):
    """Get historical insights"""
    try:
        insights = db.query(LLMInsights).order_by(LLMInsights.created_at.desc()).limit(limit).all()
        
        return [
            {
                "date": insight.created_at.strftime('%Y-%m-%d'),
                "market_summary": insight.market_summary,
                "business_analysis": insight.business_analysis,
                "confidence_score": insight.confidence_score,
                "data_points_analyzed": insight.data_points_analyzed
            }
            for insight in insights
        ]
    except Exception as e:
        logger.error(f"Error fetching insights history: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/stocks/{symbol}")
async def get_stock_data(symbol: str, days: int = 30, db: Session = Depends(get_db)):
    """Get stock data for a specific symbol"""
    try:
        # Get data for the last N days
        start_date = datetime.now() - timedelta(days=days)
        
        stock_data = db.query(StockData).filter(
            StockData.symbol == symbol.upper(),
            StockData.date >= start_date
        ).order_by(StockData.date.desc()).all()
        
        if not stock_data:
            raise HTTPException(status_code=404, detail=f"No data found for symbol {symbol}")
        
        return {
            "symbol": symbol.upper(),
            "data_points": len(stock_data),
            "date_range": {
                "start": stock_data[-1].date.strftime('%Y-%m-%d'),
                "end": stock_data[0].date.strftime('%Y-%m-%d')
            },
            "data": [
                {
                    "date": data.date.strftime('%Y-%m-%d'),
                    "open": data.open_price,
                    "high": data.high_price,
                    "low": data.low_price,
                    "close": data.close_price,
                    "volume": data.volume,
                    "adjusted_close": data.adjusted_close
                }
                for data in stock_data
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching stock data: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/pipeline/run")
async def run_pipeline():
    """Manually trigger the data pipeline"""
    try:
        pipeline = FintechDataPipeline()
        success = pipeline.run_daily_pipeline()
        
        if success:
            return {
                "status": "success",
                "message": "Pipeline completed successfully",
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Pipeline execution failed")
            
    except Exception as e:
        logger.error(f"Pipeline execution error: {e}")
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

@app.get("/logs/api")
async def get_api_logs(limit: int = 50, db: Session = Depends(get_db)):
    """Get API call logs"""
    try:
        logs = db.query(APILog).order_by(APILog.timestamp.desc()).limit(limit).all()
        
        return [
            {
                "timestamp": log.timestamp.isoformat(),
                "api_name": log.api_name,
                "endpoint": log.endpoint,
                "status_code": log.status_code,
                "response_time_ms": log.response_time_ms,
                "success": log.success,
                "error_message": log.error_message
            }
            for log in logs
        ]
    except Exception as e:
        logger.error(f"Error fetching API logs: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/business/{symbol}")
async def get_business_metrics(symbol: str, db: Session = Depends(get_db)):
    """Get business metrics for a specific symbol"""
    try:
        from models import BusinessMetrics
        
        # Get the latest business metrics for the symbol
        business_data = db.query(BusinessMetrics).filter(
            BusinessMetrics.symbol == symbol.upper()
        ).order_by(BusinessMetrics.created_at.desc()).first()
        
        if not business_data:
            raise HTTPException(status_code=404, detail=f"No business metrics found for {symbol}")
        
        return {
            "symbol": symbol.upper(),
            "last_updated": business_data.created_at.isoformat(),
            "market_metrics": {
                "market_cap": business_data.market_cap,
                "pe_ratio": business_data.pe_ratio,
                "dividend_yield": business_data.dividend_yield,
                "beta": business_data.beta
            },
            "financial_performance": {
                "revenue": business_data.revenue,
                "net_income": business_data.net_income,
                "profit_margin": business_data.profit_margin,
                "operating_margin": business_data.operating_margin
            },
            "growth_metrics": {
                "revenue_growth": business_data.revenue_growth,
                "earnings_growth": business_data.earnings_growth,
                "dividend_growth": business_data.dividend_growth
            },
            "valuation_metrics": {
                "price_to_sales": business_data.price_to_sales,
                "price_to_book": business_data.price_to_book,
                "ev_to_ebitda": business_data.ev_to_ebitda
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching business metrics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get pipeline statistics"""
    try:
        from models import BusinessMetrics
        
        # Count records
        stock_count = db.query(StockData).count()
        insights_count = db.query(LLMInsights).count()
        business_metrics_count = db.query(BusinessMetrics).count()
        api_logs_count = db.query(APILog).count()
        
        # Get latest data date
        latest_stock = db.query(StockData.date).order_by(StockData.date.desc()).first()
        latest_insight = db.query(LLMInsights.created_at).order_by(LLMInsights.created_at.desc()).first()
        latest_business = db.query(BusinessMetrics.created_at).order_by(BusinessMetrics.created_at.desc()).first()
        
        # Get success rate
        successful_calls = db.query(APILog).filter(APILog.success == True).count()
        total_calls = db.query(APILog).count()
        success_rate = (successful_calls / total_calls * 100) if total_calls > 0 else 0
        
        return {
            "database_stats": {
                "stock_records": stock_count,
                "business_metrics_records": business_metrics_count,
                "insights_records": insights_count,
                "api_logs": api_logs_count
            },
            "latest_data": {
                "stock_data": latest_stock[0].strftime('%Y-%m-%d') if latest_stock else None,
                "business_metrics": latest_business[0].strftime('%Y-%m-%d') if latest_business else None,
                "insights": latest_insight[0].strftime('%Y-%m-%d') if latest_insight else None
            },
            "api_performance": {
                "total_calls": total_calls,
                "success_rate": round(success_rate, 2)
            }
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
