import schedule
import time
import logging
import os
from pipeline import FintechDataPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_daily_pipeline():
    """Run the daily pipeline"""
    logger.info("Starting scheduled pipeline run")
    try:
        pipeline = FintechDataPipeline()
        success = pipeline.run_daily_pipeline()
        
        if success:
            logger.info("Scheduled pipeline completed successfully")
        else:
            logger.error("Scheduled pipeline failed")
            
    except Exception as e:
        logger.error(f"Scheduled pipeline error: {e}")

def main():
    """Main scheduler function"""
    logger.info("Starting fintech data pipeline scheduler")
    
    # Schedule daily run at 6 PM EST (market close + 2 hours)
    schedule.every().day.at("18:00").do(run_daily_pipeline)
    
    # For testing, you can also schedule more frequent runs
    # schedule.every(10).minutes.do(run_daily_pipeline)
    
    logger.info("Scheduler configured. Daily runs at 18:00")
    
    # Keep the scheduler running
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    main()
