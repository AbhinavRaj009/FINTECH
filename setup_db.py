from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

def setup_database():
    from database import engine
    from models import Base
    
    print("Setting up database tables...")
    try:
        print("Creating tables...")
        
        # Drop tables if they exist
        Base.metadata.drop_all(bind=engine)
        
        # Create all tables from models
        Base.metadata.create_all(bind=engine)
        
        print("✅ Tables created successfully!")
        
    except Exception as e:
        print(f"Error: {e}")
        raise

if __name__ == "__main__":
    setup_database()
    print("Database setup completed!")
