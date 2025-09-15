# Fintech Data Pipeline

A comprehensive fintech data pipeline that fetches market data, stores it in PostgreSQL, and generates AI-powered insights daily.

## �� Features

- **Data Fetching**: Daily market data from Alpha Vantage API
- **Database Storage**: PostgreSQL with SQLAlchemy ORM
- **AI Analysis**: OpenAI GPT-4 powered market insights
- **Automated Scheduling**: Daily pipeline execution
- **Web API**: FastAPI interface for data access
- **Railway Hosting**: Fully hosted on Railway.app

## �� Data Sources

- **Alpha Vantage API**: Stock prices, market indicators
- **Tracked Symbols**: SPY, QQQ, IWM, AAPL, MSFT, GOOGL, AMZN, TSLA, NVDA, META

## 🏗️ Architecture

```
Alpha Vantage API → PostgreSQL → OpenAI GPT-4 → Insights Storage
       ↓                ↓              ↓              ↓
   Stock Data    →  Database  →  LLM Analysis  →  Recommendations
```

## 🛠️ Setup

### 1. Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Required variables:
- `ALPHA_VANTAGE_API_KEY`: Get from [Alpha Vantage](https://www.alphavantage.co/support/#api-key)
- `OPENAI_API_KEY`: Get from [OpenAI](https://platform.openai.com/api-keys)
- `DATABASE_URL`: PostgreSQL connection string

### 2. Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
python -c "from database import create_tables; create_tables()"

# Run the pipeline once
python pipeline.py

# Start the web API
uvicorn main:app --reload

# Start the scheduler (for daily runs)
python scheduler.py
```

### 3. Railway Deployment

1. **Create Railway Account**: Sign up at [railway.app](https://railway.app)

2. **Deploy Database**:
   ```bash
   railway add postgresql
   ```

3. **Deploy Application**:
   ```bash
   railway login
   railway init
   railway up
   ```

4. **Set Environment Variables**:
   ```bash
   railway variables set ALPHA_VANTAGE_API_KEY=your_key
   railway variables set OPENAI_API_KEY=your_key
   ```

5. **Deploy Scheduler** (separate service):
   ```bash
   railway add --service scheduler
   railway run python scheduler.py
   ```

## 📈 Example API Response

```json
{
  "date": "2024-01-15",
  "market_summary": "Markets showed mixed signals with tech stocks leading gains...",
  "key_insights": [
    "• Technology sector outperformed with 2.3% average gain",
    "• Energy sector declined 1.2% on oil price concerns",
    "• Trading volume increased 15% from previous day"
  ],
  "recommendations": [
    "Consider rebalancing portfolio towards tech exposure",
    "Monitor energy sector for potential entry points",
    "Implement stop-loss orders for volatile positions"
  ],
  "risk_assessment": "Moderate risk environment with sector rotation patterns",
  "confidence_score": 87.5,
  "data_points_analyzed": 10
}
```

## 🔄 Daily Pipeline Flow

1. **Data Fetching** (6:00 PM EST)
   - Fetch latest stock data for tracked symbols
   - Store in PostgreSQL with daily timestamps

2. **Data Analysis**
   - Query latest market data
   - Calculate performance metrics

3. **LLM Processing**
   - Send data to OpenAI GPT-4
   - Generate market insights and recommendations

4. **Storage**
   - Store insights in database
   - Log all API calls for monitoring

## 📊 Database Schema

### StockData
- Daily OHLCV data for tracked symbols
- Adjusted prices and volume information

### LLMInsights
- Daily AI-generated market analysis
- Confidence scores and recommendations

### APILog
- API call monitoring and error tracking
- Performance metrics

## 📈 Configuration

### Rate Limiting
- Alpha Vantage: 5 calls/minute (12-second delays)
- OpenAI: Respects API limits

### Error Handling
- Comprehensive logging
- Database transaction rollbacks
- API retry logic

## 📝 Monitoring

- Health check endpoint: `/health`
- API logs: `/logs/api`
- Statistics: `/stats`
- Railway dashboard monitoring

## 🚨 Troubleshooting

### Common Issues

1. **API Rate Limits**
   - Check `/logs/api` for rate limit errors
   - Verify API key validity

2. **Database Connection**
   - Check `DATABASE_URL` format
   - Verify Railway PostgreSQL status

3. **Missing Data**
   - Check market hours (API may not have latest data)
   - Verify symbol names are correct

### Logs
```bash
# View Railway logs
railway logs

# Local development logs
tail -f app.log
```

## 🔐 Security

- Environment variables for sensitive data
- Database connection pooling
- API key rotation support
- CORS configuration

## 📈 Scaling

- Horizontal scaling with Railway
- Database connection pooling
- Async API calls
- Caching strategies

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new features
4. Submit pull request

## 📄 License

MIT License - see LICENSE file for details

## 🆘 Support

- Create GitHub issue for bugs
- Check Railway documentation
- Review API documentation for Alpha Vantage and OpenAI
```

## 13. Deployment Script

```bash:/Users/ABHI/vs code/FinTech/deploy.sh
#!/bin/bash

echo "🚀 Deploying Fintech Data Pipeline to Railway"

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI not found. Installing..."
    npm install -g @railway/cli
fi

# Login to Railway
echo "🔐 Logging into Railway..."
railway login

# Initialize project
echo "📁 Initializing Railway project..."
railway init

# Add PostgreSQL database
echo "️ Adding PostgreSQL database..."
railway add postgresql

# Set environment variables
echo "🔧 Setting environment variables..."
read -p "Enter Alpha Vantage API Key: " AV_KEY
read -p "Enter OpenAI API Key: " OPENAI_KEY

railway variables s
