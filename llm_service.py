from openai import OpenAI, Client
import logging
from datetime import datetime
from typing import Dict, Optional
import os
from database import SessionLocal
from models import LLMInsights

logger = logging.getLogger(__name__)

class LLMAnalysisService:
    """Service for generating market insights using OpenAI"""
    
    def __init__(self, api_key: str):
        try:
            self.client = OpenAI(
                api_key=api_key
            )
            self.model = "gpt-4"  # or "gpt-3.5-turbo" for a more cost-effective option
        except Exception as e:
            logger.error(f"Error initializing OpenAI client: {e}")
            self.client = None  # We'll handle this in generate_market_insights
    
    def generate_market_insights(self, market_data: Dict) -> Optional[Dict]:
        """Generate market insights and recommendations"""
        if not market_data or not market_data.get('stocks'):
            logger.warning("No market data available for analysis")
            return None
        
        if not self.client:
            logger.error("OpenAI client not initialized")
            return None
            
        logger.info("🤖 Generating AI Market Insights...")
        
        try:
            # Prepare data for LLM
            data_summary = self._prepare_data_summary(market_data)
            
            # Create prompt
            prompt = self._create_analysis_prompt(data_summary)
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a senior fintech analyst with expertise in market analysis, risk assessment, and investment recommendations. Provide concise, actionable insights based on the data provided."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            # Parse response
            analysis_text = response.choices[0].message.content
            
            # Extract structured insights
            insights = self._parse_llm_response(analysis_text)
            insights['raw_response'] = analysis_text
            
            # Store insights in database
            self.store_insights(insights, market_data)
            
            # Format a pretty output for display
            pretty_output = self._format_pretty_output(insights, market_data)
            logger.info("\n" + pretty_output)
            
            insights['pretty_output'] = pretty_output
            return insights
            
        except Exception as e:
            logger.error(f"Error generating market insights: {e}")
            return None
    
    def _format_pretty_output(self, insights: Dict, market_data: Dict) -> str:
        """Format insights into a pretty, emoji-decorated output"""
        output = []
        
        # Header
        output.append(f"🤖 AI Market Insights ({market_data.get('date', 'Today')})")
        output.append("=" * 50)
        
        # Market Summary
        output.append("\n📊 Market Summary")
        output.append("-" * 30)
        output.append(insights.get('market_summary', 'No summary available'))
        
        # Technical Analysis
        output.append("\n📈 Technical Analysis")
        output.append("-" * 30)
        for point in insights.get('technical_analysis', '').split('\n'):
            if point.strip():
                output.append(f"• {point.strip()}")
        
        # Fundamental Analysis
        output.append("\n💰 Fundamental Analysis")
        output.append("-" * 30)
        output.append(insights.get('fundamental_analysis', 'No fundamental analysis available'))
        
        # Growth Catalysts
        output.append("\n🚀 Growth Catalysts")
        output.append("-" * 30)
        for catalyst in insights.get('growth_catalysts', '').split('\n'):
            if catalyst.strip():
                output.append(f"• {catalyst.strip()}")
        
        # Investment Strategy
        output.append("\n💡 Investment Strategy")
        output.append("-" * 30)
        strategies = insights.get('investment_strategy', '').split('\n')
        for i, strategy in enumerate(strategies, 1):
            if strategy.strip():
                output.append(f"{i}. {strategy.strip()}")
        
        # Risk Analysis
        output.append("\n⚠️ Risk Analysis")
        output.append("-" * 30)
        output.append(insights.get('risk_analysis', 'No risk analysis available'))
        
        # Metrics
        output.append("\n📊 Analysis Metrics")
        output.append("-" * 30)
        output.append(f"🎯 Confidence Score: {insights.get('confidence_score', 0):.1f}/100")
        output.append(f"⚠️ Risk Rating: {insights.get('risk_rating', 5):.1f}/10")
        output.append(f"📈 Growth Potential: {insights.get('growth_potential', 5):.1f}/10")
        output.append(f"🎭 Market Sentiment: {insights.get('market_sentiment', 0):+.1f}")
        
        # Footer
        output.append("\n" + "=" * 50)
        output.append("Analysis generated by AI Financial Analyst")
        
        return "\n".join(output)
    
    def _prepare_data_summary(self, market_data: Dict) -> str:
        """Prepare market data summary for LLM"""
        date = market_data.get('date', 'Unknown')
        stocks = market_data.get('stocks', {})
        business_metrics = market_data.get('business_metrics', {})
        market_indicators = market_data.get('market_indicators', {})
        
        summary = f"📊 Market Analysis Report ({date})\n"
        summary += f"{'='*50}\n\n"
        
        # Calculate overall market performance
        total_change = 0
        positive_count = 0
        
        for symbol, data in stocks.items():
            change = data.get('change', 0)
            total_change += change
            if change > 0:
                positive_count += 1
            
            # Add emoji based on price movement
            emoji = "🟢" if change > 0 else "🔴" if change < 0 else "⚪"
            
            summary += f"{emoji} {symbol}:\n"
            summary += f"   💲 Price: ${data.get('close', 0):.2f} ({change:+.2f}%)\n"
            summary += f"   📈 Volume: {data.get('volume', 0):,}\n"
            
            # Add business metrics if available
            if symbol in business_metrics:
                metrics = business_metrics[symbol].get('overview', {})
                summary += f"   💰 Market Cap: ${float(metrics.get('MarketCapitalization', 0))/1e9:.2f}B\n"
                summary += f"   📊 P/E Ratio: {metrics.get('PERatio', 'N/A')}\n"
                summary += f"   💵 EPS: ${metrics.get('EPS', 'N/A')}\n"
                summary += f"   📈 Revenue Growth: {metrics.get('QuarterlyRevenueGrowthYOY', 'N/A')}\n"
            summary += f"{'―'*30}\n"
        
        # Calculate average change
        avg_change = total_change / len(stocks) if stocks else 0
        
        summary += f"\n📈 Market Overview\n"
        summary += f"{'='*30}\n"
        summary += f"📊 Average Change: {avg_change:+.2f}%\n"
        summary += f"✨ Positive Movers: {positive_count}/{len(stocks)}\n"
        summary += f"🎯 Total Symbols: {len(stocks)}\n"
        
        # Market sentiment indicator
        sentiment = "🟢 Bullish" if avg_change > 1 else "🟡 Neutral" if avg_change > -1 else "🔴 Bearish"
        summary += f"🎭 Market Sentiment: {sentiment}\n"
        
        # Add business metrics summary
        if business_metrics:
            summary += f"\n💼 Business Metrics Analysis\n"
            summary += f"{'='*30}\n"
            
            for symbol, metrics in business_metrics.items():
                overview = metrics.get('overview', {})
                summary += f"\n🏢 {symbol} Business Overview:\n"
                summary += f"{'―'*25}\n"
                
                # Key financial metrics with emojis
                if overview:
                    summary += f"💰 Market Cap: ${float(overview.get('MarketCapitalization', 0)) / 1e9:.2f}B\n"
                    summary += f"📊 P/E Ratio: {overview.get('PERatio', 'N/A')}\n"
                    summary += f"💵 EPS: ${overview.get('EPS', 'N/A')}\n"
                    summary += f"📈 Profit Margin: {float(overview.get('ProfitMargin', 0)) * 100:.2f}%\n"
                    summary += f"💸 Revenue (TTM): ${float(overview.get('RevenueTTM', 0)) / 1e9:.2f}B\n"
                    summary += f"📊 YoY Earnings Growth: {float(overview.get('QuarterlyEarningsGrowthYOY', 0)) * 100:.2f}%\n"
                    summary += f"📈 YoY Revenue Growth: {float(overview.get('QuarterlyRevenueGrowthYOY', 0)) * 100:.2f}%\n"
                    
                    # Add growth indicator
                    growth = float(overview.get('QuarterlyRevenueGrowthYOY', 0))
                    growth_indicator = "🚀" if growth > 20 else "📈" if growth > 0 else "📉" if growth < 0 else "➡️"
                    summary += f"{growth_indicator} Growth Trend\n"
        
        # Add market indicators
        if market_indicators:
            summary += f"\n📈 Market Indicators\n"
            summary += f"{'='*30}\n"
            
            # GDP data
            gdp_data = market_indicators.get('gdp', {})
            if gdp_data:
                latest_gdp = list(gdp_data.items())[0] if gdp_data else None
                if latest_gdp:
                    summary += f"📈 Latest GDP ({latest_gdp[0]}): {latest_gdp[1]}\n"
            
            # Unemployment data
            unemployment_data = market_indicators.get('unemployment', {})
            if unemployment_data:
                latest_unemployment = list(unemployment_data.items())[0] if unemployment_data else None
                if latest_unemployment:
                    summary += f"👥 Latest Unemployment Rate ({latest_unemployment[0]}): {latest_unemployment[1]}%\n"
        
        return summary
    
    def _create_analysis_prompt(self, data_summary: str) -> str:
        """Create analysis prompt for LLM"""
        return f"""
You are an expert fintech analyst with deep knowledge of market dynamics, financial metrics, and investment strategies. Based on the following market data, provide a detailed analysis including:

1. **Market Summary** (2-3 sentences):
   - Overall market sentiment and direction
   - Key market movers and their impact
   - Correlation with broader economic indicators

2. **Technical Analysis** (3-4 bullet points):
   - Volume analysis and price action patterns
   - Moving average trends and crossovers
   - Key support/resistance levels
   - Volatility assessment

3. **Fundamental Analysis** (3-4 sentences):
   - P/E ratios and valuation metrics compared to industry averages
   - Revenue growth and profit margin trends
   - Cash flow and balance sheet health
   - Key financial ratios analysis

4. **Sector Performance & Competition** (2-3 bullets):
   - Relative strength compared to sector peers
   - Market share and competitive advantages
   - Industry-specific metrics and trends

5. **Growth Catalysts** (3-4 points):
   - Identified growth opportunities
   - Potential market expansion areas
   - Innovation and R&D initiatives
   - Strategic advantages

6. **Risk Analysis** (comprehensive):
   - Market risks (systematic)
   - Company-specific risks (unsystematic)
   - Economic indicator impacts
   - Regulatory considerations
   - Volatility assessment

7. **Investment Strategy** (specific recommendations):
   - Short-term trading opportunities (1-30 days)
   - Medium-term positioning (1-6 months)
   - Long-term investment thesis (6+ months)
   - Asset allocation suggestions
   - Risk management tactics

8. **Quantitative Metrics**:
   - Confidence Score (0-100)
   - Risk Rating (1-10)
   - Growth Potential Score (1-10)
   - Market Sentiment Index (-5 to +5)

Data:
{data_summary}

Please format your response clearly with the sections above."""
    
    def _parse_llm_response(self, response: str) -> Dict:
        """Parse LLM response into structured format"""
        try:
            # More sophisticated parsing with detailed metrics
            sections = response.split('\n\n')
            
            insights = {
                'market_summary': '',
                'technical_analysis': '',
                'fundamental_analysis': '',
                'sector_performance': '',
                'growth_catalysts': '',
                'risk_analysis': '',
                'investment_strategy': '',
                'confidence_score': 75.0,
                'risk_rating': 5.0,
                'growth_potential': 5.0,
                'market_sentiment': 0.0,
                'technical_indicators': {},
                'fundamental_metrics': {},
                'data_points_analyzed': 0
            }
            
            current_section = None
            content_lines = []
            
            for line in response.split('\n'):
                line = line.strip()
                if not line:
                    continue
                
                # Detect sections
                if 'market summary' in line.lower():
                    current_section = 'market_summary'
                    content_lines = []
                elif 'technical analysis' in line.lower():
                    current_section = 'technical_analysis'
                    content_lines = []
                elif 'fundamental analysis' in line.lower():
                    current_section = 'fundamental_analysis'
                    content_lines = []
                elif 'sector performance' in line.lower():
                    current_section = 'sector_performance'
                    content_lines = []
                elif 'growth catalysts' in line.lower():
                    current_section = 'growth_catalysts'
                    content_lines = []
                elif 'risk analysis' in line.lower():
                    current_section = 'risk_analysis'
                    content_lines = []
                elif 'investment strategy' in line.lower():
                    current_section = 'investment_strategy'
                    content_lines = []
                elif 'quantitative metrics' in line.lower():
                    current_section = 'metrics'
                    content_lines = []
                else:
                    if current_section and line:
                        content_lines.append(line)
                        insights[current_section] = '\n'.join(content_lines)
                        
                        # Extract metrics from the Quantitative Metrics section
                        if current_section == 'metrics':
                            if 'confidence score' in line.lower():
                                try:
                                    score = float(line.split(':')[-1].strip().split('/')[0])
                                    insights['confidence_score'] = score
                                except:
                                    pass
                            elif 'risk rating' in line.lower():
                                try:
                                    score = float(line.split(':')[-1].strip().split('/')[0])
                                    insights['risk_rating'] = score
                                except:
                                    pass
                            elif 'growth potential' in line.lower():
                                try:
                                    score = float(line.split(':')[-1].strip().split('/')[0])
                                    insights['growth_potential'] = score
                                except:
                                    pass
                            elif 'market sentiment' in line.lower():
                                try:
                                    score = float(line.split(':')[-1].strip())
                                    insights['market_sentiment'] = score
                                except:
                                    pass
            
            # Count data points analyzed
            insights['data_points_analyzed'] = response.count('$') + response.count('%')
            
            return insights
            
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return {
                'market_summary': response[:200] + '...',
                'technical_analysis': 'Analysis completed',
                'fundamental_analysis': 'Analysis completed',
                'sector_performance': 'Analysis completed',
                'growth_catalysts': 'Opportunities identified',
                'risk_analysis': 'Standard market risks apply',
                'investment_strategy': 'Review market data',
                'confidence_score': 50.0,
                'risk_rating': 5.0,
                'growth_potential': 5.0,
                'market_sentiment': 0.0
            }
    
    def store_insights(self, insights: Dict, market_data: Dict) -> bool:
        """Store LLM insights in database"""
        db = SessionLocal()
        
        try:
            # Check if insights already exist for this date
            date_str = market_data.get('date')
            if date_str:
                existing = db.query(LLMInsights).filter(
                    LLMInsights.date == datetime.strptime(date_str, '%Y-%m-%d')
                ).first()
                
                if existing:
                    logger.info(f"Insights already exist for {date_str}")
                    return True
            
            # Create new insights record
            llm_insights = LLMInsights(
                date=datetime.strptime(date_str, '%Y-%m-%d') if date_str else datetime.now(),
                market_summary=insights.get('market_summary', ''),
                technical_analysis=insights.get('technical_analysis', ''),
                fundamental_analysis=insights.get('fundamental_analysis', ''),
                sector_performance=insights.get('sector_performance', ''),
                growth_catalysts=insights.get('growth_catalysts', ''),
                risk_analysis=insights.get('risk_analysis', ''),
                investment_strategy=insights.get('investment_strategy', ''),
                confidence_score=insights.get('confidence_score', 0.0),
                risk_rating=insights.get('risk_rating', 5.0),
                growth_potential=insights.get('growth_potential', 5.0),
                market_sentiment=insights.get('market_sentiment', 0.0),
                technical_indicators=insights.get('technical_indicators', {}),
                fundamental_metrics=insights.get('fundamental_metrics', {}),
                data_points_analyzed=insights.get('data_points_analyzed', 0)
            )
            
            db.add(llm_insights)
            db.commit()
            
            logger.info("Successfully stored LLM insights")
            return True
            
        except Exception as e:
            logger.error(f"Error storing insights: {e}")
            db.rollback()
            return False
        finally:
            db.close()
