"""
Tools for EcoHome Energy Advisor Agent
"""
import os
import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from models.energy import DatabaseManager

# Load environment variables
load_dotenv()

# Initialize database manager
db_manager = DatabaseManager()

@tool
def get_weather_forecast(location: str, days: int = 3) -> Dict[str, Any]:
    """
    Get weather forecast for a specific location and number of days.
    
    Args:
        location (str): Location to get weather for (e.g., "San Francisco, CA")
        days (int): Number of days to forecast (1-7)
    
    Returns:
        Dict[str, Any]: Weather forecast data including temperature, conditions, and solar irradiance
    """
    try:
        import requests
        
        # Get API key from environment
        api_key = os.getenv("OPENWEATHER_API_KEY")
        
        if not api_key:
            # Fallback to mock data if no API key
            return _generate_mock_weather(location, days)
        
        # OpenWeatherMap API endpoint
        base_url = "http://api.openweathermap.org/data/2.5/forecast"
        
        params = {
            "q": location,
            "appid": api_key,
            "units": "metric",
            "cnt": min(days * 8, 40)  # 8 forecasts per day (3-hour intervals), max 40
        }
        
        response = requests.get(base_url, params=params, timeout=10)
        
        if response.status_code != 200:
            # Fallback to mock data on API error
            return _generate_mock_weather(location, days)
        
        data = response.json()
        
        # Check if data is valid
        if "list" not in data or not data["list"]:
            # Fallback to mock data if response is empty
            return _generate_mock_weather(location, days)
        
        # Parse API response
        forecast = {
            "location": location,
            "forecast_days": days,
            "current": {
                "temperature_c": round(data["list"][0]["main"]["temp"], 1),
                "condition": data["list"][0]["weather"][0]["main"].lower(),
                "humidity": data["list"][0]["main"]["humidity"],
                "wind_speed": round(data["list"][0]["wind"]["speed"], 1)
            },
            "daily": []
        }
        
        # Group by day and calculate daily summaries
        daily_data = {}
        for item in data["list"][:days * 8]:
            date = datetime.fromtimestamp(item["dt"]).strftime("%Y-%m-%d")
            hour = datetime.fromtimestamp(item["dt"]).hour
            
            if date not in daily_data:
                daily_data[date] = {
                    "date": date,
                    "temperature_high": item["main"]["temp_max"],
                    "temperature_low": item["main"]["temp_min"],
                    "condition": item["weather"][0]["main"].lower(),
                    "humidity": item["main"]["humidity"],
                    "wind_speed": item["wind"]["speed"],
                    "hourly": []
                }
            
            # Update daily highs/lows
            daily_data[date]["temperature_high"] = max(
                daily_data[date]["temperature_high"], 
                item["main"]["temp_max"]
            )
            daily_data[date]["temperature_low"] = min(
                daily_data[date]["temperature_low"], 
                item["main"]["temp_min"]
            )
            
            # Calculate solar irradiance based on cloud cover and time
            clouds = item["clouds"]["all"]  # 0-100%
            
            # Solar irradiance estimation (W/m²)
            if 6 <= hour <= 18:  # Daylight hours
                hour_factor = 1 - abs(hour - 12) / 6  # Peak at noon
                base_irradiance = 1000 * hour_factor  # Max 1000 W/m²
                cloud_factor = (100 - clouds) / 100  # Reduce by cloud cover
                solar_irradiance = round(base_irradiance * cloud_factor, 1)
            else:
                solar_irradiance = 0
            
            daily_data[date]["hourly"].append({
                "hour": hour,
                "temperature_c": round(item["main"]["temp"], 1),
                "condition": item["weather"][0]["main"].lower(),
                "solar_irradiance": solar_irradiance,
                "humidity": item["main"]["humidity"],
                "wind_speed": round(item["wind"]["speed"], 1),
                "clouds": clouds
            })
        
        # Convert to list and round values
        for day_data in daily_data.values():
            day_data["temperature_high"] = round(day_data["temperature_high"], 1)
            day_data["temperature_low"] = round(day_data["temperature_low"], 1)
            day_data["wind_speed"] = round(day_data["wind_speed"], 1)
            forecast["daily"].append(day_data)
        
        return forecast
        
    except Exception as e:
        # Fallback to mock data on any error
        return _generate_mock_weather(location, days)


def _generate_mock_weather(location: str, days: int) -> Dict[str, Any]:
    """Generate mock weather data when API is unavailable"""
    conditions = ["sunny", "partly_cloudy", "cloudy", "rainy"]
    condition_weights = [0.4, 0.3, 0.2, 0.1]
    
    # Base temperature varies by season (simplified)
    month = datetime.now().month
    if month in [12, 1, 2]:  # Winter
        base_temp = random.uniform(5, 15)
    elif month in [3, 4, 5]:  # Spring
        base_temp = random.uniform(12, 22)
    elif month in [6, 7, 8]:  # Summer
        base_temp = random.uniform(22, 32)
    else:  # Fall
        base_temp = random.uniform(10, 20)
    
    forecast = {
        "location": location,
        "forecast_days": days,
        "current": {
            "temperature_c": round(base_temp + random.uniform(-2, 2), 1),
            "condition": random.choices(conditions, weights=condition_weights)[0],
            "humidity": random.randint(40, 80),
            "wind_speed": round(random.uniform(2, 15), 1)
        },
        "daily": []
    }
    
    for day in range(days):
        day_date = (datetime.now() + timedelta(days=day)).strftime("%Y-%m-%d")
        day_condition = random.choices(conditions, weights=condition_weights)[0]
        day_temp_high = base_temp + random.uniform(2, 5)
        day_temp_low = base_temp - random.uniform(2, 5)
        
        hourly_data = []
        for hour in range(24):
            # Temperature variation throughout day
            hour_temp_factor = -abs(hour - 14) / 10  # Peak at 2 PM
            temp = base_temp + hour_temp_factor * 5 + random.uniform(-1, 1)
            
            # Solar irradiance calculation
            if 6 <= hour <= 18:
                hour_factor = 1 - abs(hour - 12) / 6
                base_irradiance = 1000 * hour_factor
                
                # Reduce by weather condition
                if day_condition == "sunny":
                    cloud_factor = random.uniform(0.85, 1.0)
                elif day_condition == "partly_cloudy":
                    cloud_factor = random.uniform(0.5, 0.7)
                elif day_condition == "cloudy":
                    cloud_factor = random.uniform(0.2, 0.4)
                else:  # rainy
                    cloud_factor = random.uniform(0.05, 0.15)
                
                solar_irradiance = round(base_irradiance * cloud_factor, 1)
            else:
                solar_irradiance = 0
            
            hourly_data.append({
                "hour": hour,
                "temperature_c": round(temp, 1),
                "condition": day_condition,
                "solar_irradiance": solar_irradiance,
                "humidity": random.randint(40, 80),
                "wind_speed": round(random.uniform(2, 15), 1)
            })
        
        forecast["daily"].append({
            "date": day_date,
            "temperature_high": round(day_temp_high, 1),
            "temperature_low": round(day_temp_low, 1),
            "condition": day_condition,
            "humidity": random.randint(40, 80),
            "wind_speed": round(random.uniform(2, 15), 1),
            "hourly": hourly_data
        })
    
    return forecast 

@tool
def get_electricity_prices(date: str = None) -> Dict[str, Any]:
    """
    Get electricity prices for a specific date or current day.
    
    Args:
        date (str): Date in YYYY-MM-DD format (defaults to today)
    
    Returns:
        Dict[str, Any]: Electricity pricing data with hourly rates
    """
    try:
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        # Try to get API-based pricing if configured
        api_key = os.getenv("EIA_API_KEY")
        
        if api_key:
            # Try to use EIA API for real pricing data
            import requests
            
            try:
                # Note: This is a simplified example - actual EIA API requires more complex queries
                # For production, you'd need to query specific utility pricing data
                base_url = "https://api.eia.gov/v2/electricity/retail-sales/data/"
                params = {
                    "api_key": api_key,
                    "frequency": "hourly",
                    "data[0]": "price",
                    "start": date,
                    "end": date
                }
                
                response = requests.get(base_url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    # Parse API response (structure depends on API)
                    # For now, fall back to mock data
                    return _generate_mock_pricing(date)
            except:
                pass
        
        # Generate realistic mock pricing data
        return _generate_mock_pricing(date)
        
    except Exception as e:
        # Return error-safe mock data
        return _generate_mock_pricing(date if date else datetime.now().strftime("%Y-%m-%d"))


def _generate_mock_pricing(date: str) -> Dict[str, Any]:
    """Generate realistic time-of-use electricity pricing data"""
    
    # Base prices (USD per kWh) - realistic for California-style TOU rates
    base_price = 0.15
    
    # Time-of-use multipliers
    # Super off-peak: 12 AM - 6 AM (0.7x)
    # Off-peak: 6 AM - 4 PM and 9 PM - 12 AM (1.0x)
    # Peak: 4 PM - 9 PM (1.8x)
    
    # Seasonal adjustment (higher in summer)
    target_date = datetime.strptime(date, "%Y-%m-%d")
    month = target_date.month
    
    if month in [6, 7, 8, 9]:  # Summer months
        seasonal_multiplier = 1.2
    elif month in [12, 1, 2]:  # Winter months
        seasonal_multiplier = 1.1
    else:  # Spring/Fall
        seasonal_multiplier = 1.0
    
    # Day of week adjustment (slightly lower on weekends)
    day_of_week = target_date.weekday()
    weekend_discount = 0.95 if day_of_week >= 5 else 1.0
    
    prices = {
        "date": date,
        "pricing_type": "time_of_use",
        "currency": "USD",
        "unit": "per_kWh",
        "base_rate": round(base_price * seasonal_multiplier * weekend_discount, 4),
        "hourly_rates": []
    }
    
    for hour in range(24):
        # Determine period and rate
        if 0 <= hour < 6:
            period = "super_off_peak"
            period_multiplier = 0.7
            demand_charge = 0.0
        elif 16 <= hour < 21:  # 4 PM - 9 PM
            period = "peak"
            period_multiplier = 1.8
            # Demand charge applies during peak hours (per kW)
            demand_charge = 0.15
        else:
            period = "off_peak"
            period_multiplier = 1.0
            demand_charge = 0.0
        
        # Calculate final rate
        rate = base_price * seasonal_multiplier * weekend_discount * period_multiplier
        
        # Add some random variation (+/- 5%) to simulate real-time pricing
        rate_variation = random.uniform(0.95, 1.05)
        final_rate = round(rate * rate_variation, 4)
        
        prices["hourly_rates"].append({
            "hour": hour,
            "rate": final_rate,
            "period": period,
            "demand_charge": demand_charge,
            "time_range": f"{hour:02d}:00-{(hour+1)%24:02d}:00"
        })
    
    # Add summary statistics
    rates_only = [r["rate"] for r in prices["hourly_rates"]]
    prices["summary"] = {
        "average_rate": round(sum(rates_only) / len(rates_only), 4),
        "peak_rate": round(max(rates_only), 4),
        "off_peak_rate": round(min(rates_only), 4),
        "peak_hours": "16:00-21:00",
        "off_peak_hours": "00:00-06:00, 06:00-16:00, 21:00-24:00",
        "best_time_to_use_energy": "00:00-06:00 (super off-peak)"
    }
    
    return prices 

@tool
def query_energy_usage(start_date: str, end_date: str, device_type: str = None) -> Dict[str, Any]:
    """
    Query energy usage data from the database for a specific date range.
    
    Args:
        start_date (str): Start date in YYYY-MM-DD format
        end_date (str): End date in YYYY-MM-DD format
        device_type (str): Optional device type filter (e.g., "EV", "HVAC", "appliance")
    
    Returns:
        Dict[str, Any]: Energy usage data with consumption details
    """
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        
        records = db_manager.get_usage_by_date_range(start_dt, end_dt)
        
        if device_type:
            records = [r for r in records if r.device_type == device_type]
        
        usage_data = {
            "start_date": start_date,
            "end_date": end_date,
            "device_type": device_type,
            "total_records": len(records),
            "total_consumption_kwh": round(sum(r.consumption_kwh for r in records), 2),
            "total_cost_usd": round(sum(r.cost_usd or 0 for r in records), 2),
            "records": []
        }
        
        for record in records:
            usage_data["records"].append({
                "timestamp": record.timestamp.isoformat(),
                "consumption_kwh": record.consumption_kwh,
                "device_type": record.device_type,
                "device_name": record.device_name,
                "cost_usd": record.cost_usd
            })
        
        return usage_data
    except Exception as e:
        return {"error": f"Failed to query energy usage: {str(e)}"}

@tool
def query_solar_generation(start_date: str, end_date: str) -> Dict[str, Any]:
    """
    Query solar generation data from the database for a specific date range.
    
    Args:
        start_date (str): Start date in YYYY-MM-DD format
        end_date (str): End date in YYYY-MM-DD format
    
    Returns:
        Dict[str, Any]: Solar generation data with production details
    """
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        
        records = db_manager.get_generation_by_date_range(start_dt, end_dt)
        
        generation_data = {
            "start_date": start_date,
            "end_date": end_date,
            "total_records": len(records),
            "total_generation_kwh": round(sum(r.generation_kwh for r in records), 2),
            "average_daily_generation": round(sum(r.generation_kwh for r in records) / max(1, (end_dt - start_dt).days), 2),
            "records": []
        }
        
        for record in records:
            generation_data["records"].append({
                "timestamp": record.timestamp.isoformat(),
                "generation_kwh": record.generation_kwh,
                "weather_condition": record.weather_condition,
                "temperature_c": record.temperature_c,
                "solar_irradiance": record.solar_irradiance
            })
        
        return generation_data
    except Exception as e:
        return {"error": f"Failed to query solar generation: {str(e)}"}

@tool
def get_recent_energy_summary(hours: int = 24) -> Dict[str, Any]:
    """
    Get a summary of recent energy usage and solar generation.
    
    Args:
        hours (int): Number of hours to look back (default 24)
    
    Returns:
        Dict[str, Any]: Summary of recent energy data
    """
    try:
        usage_records = db_manager.get_recent_usage(hours)
        generation_records = db_manager.get_recent_generation(hours)
        
        summary = {
            "time_period_hours": hours,
            "usage": {
                "total_consumption_kwh": round(sum(r.consumption_kwh for r in usage_records), 2),
                "total_cost_usd": round(sum(r.cost_usd or 0 for r in usage_records), 2),
                "device_breakdown": {}
            },
            "generation": {
                "total_generation_kwh": round(sum(r.generation_kwh for r in generation_records), 2),
                "average_weather": "sunny" if generation_records else "unknown"
            }
        }
        
        # Calculate device breakdown
        for record in usage_records:
            device = record.device_type or "unknown"
            if device not in summary["usage"]["device_breakdown"]:
                summary["usage"]["device_breakdown"][device] = {
                    "consumption_kwh": 0,
                    "cost_usd": 0,
                    "records": 0
                }
            summary["usage"]["device_breakdown"][device]["consumption_kwh"] += record.consumption_kwh
            summary["usage"]["device_breakdown"][device]["cost_usd"] += record.cost_usd or 0
            summary["usage"]["device_breakdown"][device]["records"] += 1
        
        # Round the breakdown values
        for device_data in summary["usage"]["device_breakdown"].values():
            device_data["consumption_kwh"] = round(device_data["consumption_kwh"], 2)
            device_data["cost_usd"] = round(device_data["cost_usd"], 2)
        
        return summary
    except Exception as e:
        return {"error": f"Failed to get recent energy summary: {str(e)}"}

@tool
def search_energy_tips(query: str, max_results: int = 5) -> Dict[str, Any]:
    """
    Search for energy-saving tips and best practices using RAG.
    
    Args:
        query (str): Search query for energy tips
        max_results (int): Maximum number of results to return
    
    Returns:
        Dict[str, Any]: Relevant energy tips and best practices
    """
    try:
        # Initialize vector store if it doesn't exist
        persist_directory = "data/vectorstore"
        if not os.path.exists(persist_directory):
            os.makedirs(persist_directory)
        
        # Load documents if vector store doesn't exist
        if not os.path.exists(os.path.join(persist_directory, "chroma.sqlite3")):
            # Load documents
            documents = []
            for doc_path in ["data/documents/tip_device_best_practices.txt", "data/documents/tip_energy_savings.txt"]:
                if os.path.exists(doc_path):
                    loader = TextLoader(doc_path)
                    docs = loader.load()
                    documents.extend(docs)
            
            # Split documents
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(documents)
            
            # Create vector store
            embeddings = OpenAIEmbeddings(
                base_url="https://openai.vocareum.com/v1",
                api_key=os.getenv("VOCAREUM_API_KEY")
            )
            vectorstore = Chroma.from_documents(
                documents=splits,
                embedding=embeddings,
                persist_directory=persist_directory
            )
        else:
            # Load existing vector store
            embeddings = OpenAIEmbeddings(
                base_url="https://openai.vocareum.com/v1",
                api_key=os.getenv("VOCAREUM_API_KEY")
            )
            vectorstore = Chroma(
                persist_directory=persist_directory,
                embedding_function=embeddings
            )
        
        # Search for relevant documents
        docs = vectorstore.similarity_search(query, k=max_results)
        
        results = {
            "query": query,
            "total_results": len(docs),
            "tips": []
        }
        
        for i, doc in enumerate(docs):
            results["tips"].append({
                "rank": i + 1,
                "content": doc.page_content,
                "source": doc.metadata.get("source", "unknown"),
                "relevance_score": "high" if i < 2 else "medium" if i < 4 else "low"
            })
        
        return results
    except Exception as e:
        return {"error": f"Failed to search energy tips: {str(e)}"}

@tool
def calculate_energy_savings(device_type: str, current_usage_kwh: float, 
                           optimized_usage_kwh: float, price_per_kwh: float = 0.12) -> Dict[str, Any]:
    """
    Calculate potential energy savings from optimization.
    
    Args:
        device_type (str): Type of device being optimized
        current_usage_kwh (float): Current energy usage in kWh
        optimized_usage_kwh (float): Optimized energy usage in kWh
        price_per_kwh (float): Price per kWh (default 0.12)
    
    Returns:
        Dict[str, Any]: Savings calculation results
    """
    savings_kwh = current_usage_kwh - optimized_usage_kwh
    savings_usd = savings_kwh * price_per_kwh
    savings_percentage = (savings_kwh / current_usage_kwh) * 100 if current_usage_kwh > 0 else 0
    
    return {
        "device_type": device_type,
        "current_usage_kwh": current_usage_kwh,
        "optimized_usage_kwh": optimized_usage_kwh,
        "savings_kwh": round(savings_kwh, 2),
        "savings_usd": round(savings_usd, 2),
        "savings_percentage": round(savings_percentage, 1),
        "price_per_kwh": price_per_kwh,
        "annual_savings_usd": round(savings_usd * 365, 2)
    }


TOOL_KIT = [
    get_weather_forecast,
    get_electricity_prices,
    query_energy_usage,
    query_solar_generation,
    get_recent_energy_summary,
    search_energy_tips,
    calculate_energy_savings
]
