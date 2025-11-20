"""
Run database and RAG setup for EcoHome Energy Advisor
"""
import os
import sys
from datetime import datetime, timedelta
import random

print("=" * 80)
print("ECOHOME ENERGY ADVISOR - SETUP SCRIPT")
print("=" * 80)
print()

# =============================================================================
# STEP 1: DATABASE SETUP
# =============================================================================

print("STEP 1: Setting up database...")
print("-" * 80)

try:
    from models.energy import DatabaseManager
    
    # Create database manager
    db_manager = DatabaseManager("data/energy_data.db")
    
    # Create tables
    db_manager.create_tables()
    print("✓ Database tables created")
    
    # Generate sample energy usage data
    device_types = {
        'EV': {'base_kwh': 10, 'variation': 5, 'peak_hours': [18, 19, 20, 21]},
        'HVAC': {'base_kwh': 2, 'variation': 1, 'peak_hours': [12, 13, 14, 15, 16, 17]},
        'appliance': {'base_kwh': 1.5, 'variation': 0.5, 'peak_hours': [19, 20, 21, 22]}
    }
    
    start_date = datetime.now() - timedelta(days=30)
    records_created = 0
    
    print("Generating energy usage data...")
    for day in range(30):
        current_date = start_date + timedelta(days=day)
        
        for hour in range(24):
            timestamp = current_date.replace(hour=hour, minute=0, second=0, microsecond=0)
            
            for device_type, config in device_types.items():
                base_consumption = config['base_kwh']
                variation = random.uniform(-config['variation'], config['variation'])
                peak_multiplier = 1.5 if hour in config['peak_hours'] else 0.8
                consumption = max(0, (base_consumption + variation) * peak_multiplier)
                price_per_kwh = 0.15 if hour in config['peak_hours'] else 0.10
                cost = consumption * price_per_kwh
                
                device_names = {
                    'EV': 'Tesla Model 3',
                    'HVAC': 'Main AC Unit',
                    'appliance': random.choice(['Dishwasher', 'Washing Machine', 'Dryer'])
                }
                
                db_manager.add_usage_record(
                    timestamp=timestamp,
                    consumption_kwh=consumption,
                    device_type=device_type,
                    device_name=device_names[device_type],
                    cost_usd=cost
                )
                records_created += 1
    
    print(f"✓ Created {records_created} energy usage records")
    
    # Generate solar generation data
    weather_conditions = {
        'sunny': {'multiplier': 1.0, 'probability': 0.4},
        'partly_cloudy': {'multiplier': 0.6, 'probability': 0.3},
        'cloudy': {'multiplier': 0.3, 'probability': 0.2},
        'rainy': {'multiplier': 0.1, 'probability': 0.1}
    }
    
    generation_records = 0
    print("Generating solar generation data...")
    
    for day in range(30):
        current_date = start_date + timedelta(days=day)
        weather_choice = random.choices(
            list(weather_conditions.keys()),
            weights=[weather_conditions[w]['probability'] for w in weather_conditions.keys()]
        )[0]
        weather_multiplier = weather_conditions[weather_choice]['multiplier']
        
        for hour in range(24):
            timestamp = current_date.replace(hour=hour, minute=0, second=0, microsecond=0)
            
            if 6 <= hour <= 18:
                hour_factor = 1 - abs(hour - 12) / 6
                base_generation = 5.0 * hour_factor
                generation = base_generation * weather_multiplier * random.uniform(0.8, 1.2)
                generation = max(0, generation)
                base_temp = 20 + random.uniform(-5, 5)
                temp_factor = 1.0 if 15 <= base_temp <= 35 else 0.9
                irradiance = 800 * hour_factor * weather_multiplier if generation > 0 else 0
                
                db_manager.add_generation_record(
                    timestamp=timestamp,
                    generation_kwh=generation,
                    weather_condition=weather_choice,
                    temperature_c=base_temp * temp_factor,
                    solar_irradiance=irradiance
                )
                generation_records += 1
    
    print(f"✓ Created {generation_records} solar generation records")
    print()
    
except Exception as e:
    print(f"✗ Error setting up database: {e}")
    sys.exit(1)

# =============================================================================
# STEP 2: RAG SETUP
# =============================================================================

print("STEP 2: Setting up RAG pipeline...")
print("-" * 80)

try:
    from langchain_chroma import Chroma
    from langchain_openai import OpenAIEmbeddings
    from langchain_community.document_loaders import TextLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Load documents
    documents = []
    document_paths = [
        "data/documents/tip_device_best_practices.txt",
        "data/documents/tip_energy_savings.txt",
        "data/documents/tip_hvac_optimization.txt",
        "data/documents/tip_smart_home_automation.txt",
        "data/documents/tip_renewable_energy_integration.txt",
        "data/documents/tip_seasonal_energy_management.txt",
        "data/documents/tip_energy_storage_optimization.txt"
    ]
    
    print("Loading energy-saving documents...")
    for doc_path in document_paths:
        if os.path.exists(doc_path):
            loader = TextLoader(doc_path)
            docs = loader.load()
            documents.extend(docs)
            print(f"  ✓ Loaded {os.path.basename(doc_path)}")
        else:
            print(f"  ✗ Warning: {doc_path} not found")
    
    print(f"\n✓ Total documents loaded: {len(documents)}")
    
    # Split documents
    print("Splitting documents into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    splits = text_splitter.split_documents(documents)
    print(f"✓ Split into {len(splits)} chunks")
    
    # Create vector store
    print("Creating vector store...")
    persist_directory = "data/vectorstore"
    os.makedirs(persist_directory, exist_ok=True)
    
    # Check if we have API key
    api_key = os.getenv("VOCAREUM_API_KEY")
    if not api_key:
        print("⚠ Warning: VOCAREUM_API_KEY not found in environment")
        print("  Please create a .env file with your API key to enable RAG")
        print("  The agent will still work but without knowledge base retrieval")
    else:
        embeddings = OpenAIEmbeddings(
            base_url="https://openai.vocareum.com/v1",
            api_key=api_key
        )
        
        vectorstore = Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory=persist_directory
        )
        
        print(f"✓ Vector store created with {len(splits)} vectors")
        print(f"✓ Persisted to {persist_directory}")
    
    print()
    
except Exception as e:
    print(f"✗ Error setting up RAG: {e}")
    print("  Note: RAG requires VOCAREUM_API_KEY in .env file")
    print("  The system will still work but without knowledge base retrieval")
    print()

# =============================================================================
# SUMMARY
# =============================================================================

print("=" * 80)
print("SETUP COMPLETE!")
print("=" * 80)
print()
print("Next steps:")
print("  1. Ensure you have a .env file with VOCAREUM_API_KEY set")
print("  2. Optionally add OPENWEATHERMAP_API_KEY for real weather data")
print("  3. Run the evaluation notebook: 03_run_and_evaluate.ipynb")
print()
print("To run the agent:")
print("  from agent import Agent")
print("  agent = Agent(instructions='...your prompt...')")
print("  response = agent.invoke('Your question', context='Location: ...')")
print()
print("=" * 80)

