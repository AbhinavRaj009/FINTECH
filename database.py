import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from models import Base
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:PFwBFkCeWcyPQSgkiHICUnyHozamxsqp@tramway.proxy.rlwy.net:35883/railway")
# Configure engine with more robust settings
engine = create_engine(
    DATABASE_URL,
    pool_size=10,              # Increased pool size
    max_overflow=20,           # Allow more overflow connections
    pool_timeout=60,           # Longer timeout for getting connection from pool
    pool_pre_ping=True,        # Check connection is alive before using
    pool_recycle=300,         # Recycle connections more frequently
    connect_args={
        'connect_timeout': 30,  # Longer connection timeout
        'keepalives': 1,       # Enable keepalive
        'keepalives_idle': 30, # Time between keepalive probes
        'keepalives_interval': 10, # Time between probes if no response
        'keepalives_count': 5,  # Max failed probes before connection dies
        'application_name': 'fintech_pipeline'
    },
    echo=False  # Set to True for SQL debugging
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db(retries=3, delay=5):
    """Get database session with retry logic"""
    import time
    from sqlalchemy.exc import OperationalError
    
    for attempt in range(retries):
        try:
            db = SessionLocal()
            db.execute(text("SELECT 1"))  # Test the connection
            return db
        except OperationalError as e:
            if attempt == retries - 1:
                logger.error(f"Failed to get database connection after {retries} attempts: {e}")
                raise
            else:
                logger.warning(f"Database connection attempt {attempt + 1} failed, retrying in {delay} seconds...")
                time.sleep(delay)
                delay *= 2  # Exponential backoff

def create_tables():
    """Create all database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise

def test_connection(retries=3, delay=5):
    """Test database connection with retries"""
    import time
    
    for attempt in range(retries):
        try:
            with engine.connect() as connection:
                result = connection.execute(text("SELECT 1")).fetchone()
                logger.info("Database connection successful")
                return True
        except Exception as e:
            if attempt == retries - 1:
                logger.error(f"Database connection failed after {retries} attempts: {e}")
                return False
            else:
                logger.warning(f"Database connection attempt {attempt + 1} failed, retrying in {delay} seconds...")
                time.sleep(delay)
                delay *= 2  # Exponential backoff
