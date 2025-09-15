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
echo "��️ Adding PostgreSQL database..."
railway add postgresql

# Set environment variables
echo "🔧 Setting environment variables..."
read -p "Enter Alpha Vantage API Key: " AV_KEY
read -p "Enter OpenAI API Key: " OPENAI_KEY

# Set the environment variables in Railway
echo "Setting environment variables in Railway..."
railway variables set ALPHA_VANTAGE_API_KEY="$AV_KEY" OPENAI_API_KEY="$OPENAI_KEY"

# Deploy the application
echo "🚀 Deploying application..."
railway up

echo "✅ Deployment complete! Your Fintech Data Pipeline is now running on Railway."
echo "📊 You can access your API at the URL provided by Railway."
echo "💡 Remember to run database migrations if needed."
