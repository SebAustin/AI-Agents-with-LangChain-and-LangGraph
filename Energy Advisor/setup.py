#!/usr/bin/env python3
"""
Setup script for Energy Advisor Agent
Runs database setup and RAG initialization
"""

import os
import sys
from datetime import datetime, timedelta
import random

def setup_database():
    """Initialize database and populate with sample data"""
    print("=" * 80)
    print("STEP 1: Database Setup")
    print("=" * 80)
    
    try:
        from models.energy import DatabaseManager
        
        # Create data directory
        os.makedirs('data', exist_ok=True)
        
        # Create database manager
        db_manager = DatabaseManager('data/energy_data.db')
        db_manager.create_tables()
        print('✓ Database tables created')
        
        # Device types and their typical consumption patterns
        device_types = {
            'EV': {'base_kwh': 10, 'variation': 5, 'peak_hours': [18, 19, 20, 21]},
            'HVAC': {'base_kwh': 2, 'variation': 1, 'peak_hours': [12, 13, 14, 15, 16, 17]},
            'appliance': {'base_kwh': 1.5, 'variation': 0.5, 'peak_hours': [19, 20, 21, 22]}
        }
        
        # Generate data for the past 30 days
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
        
        print(f'✓ Created {records_created} energy usage records')
        
        # Generate solar generation data
        print("Generating solar generation data...")
        weather_conditions = {
            'sunny': {'multiplier': 1.0, 'probability': 0.4},
            'partly_cloudy': {'multiplier': 0.6, 'probability': 0.3},
            'cloudy': {'multiplier': 0.3, 'probability': 0.2},
            'rainy': {'multiplier': 0.1, 'probability': 0.1}
        }
        
        generation_records = 0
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
        
        print(f'✓ Created {generation_records} solar generation records')
        print('✓ Database setup complete!')
        print()
        return True
        
    except Exception as e:
        print(f'✗ Database setup failed: {str(e)}')
        return False


def setup_rag():
    """Initialize RAG pipeline with vector store"""
    print("=" * 80)
    print("STEP 2: RAG Pipeline Setup")
    print("=" * 80)
    
    try:
        from langchain_chroma import Chroma
        from langchain_openai import OpenAIEmbeddings
        from langchain_community.document_loaders import TextLoader
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from dotenv import load_dotenv
        
        load_dotenv()
        
        # Load documents
        print("Loading energy-saving documents...")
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
        
        for doc_path in document_paths:
            if os.path.exists(doc_path):
                loader = TextLoader(doc_path)
                docs = loader.load()
                documents.extend(docs)
                print(f"  ✓ Loaded {doc_path}")
            else:
                print(f"  ✗ Warning: {doc_path} not found")
        
        print(f"✓ Total documents loaded: {len(documents)}")
        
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
        
        embeddings = OpenAIEmbeddings(
            base_url="https://openai.vocareum.com/v1",
            api_key=os.getenv("VOCAREUM_API_KEY")
        )
        
        vectorstore = Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory=persist_directory
        )
        
        print(f"✓ Vector store created at {persist_directory}")
        print(f"✓ Total vectors stored: {len(splits)}")
        
        # Test the vector store
        print("\nTesting vector store...")
        test_query = "electric vehicle charging"
        results = vectorstore.similarity_search(test_query, k=2)
        print(f"✓ Test search for '{test_query}' returned {len(results)} results")
        
        print('✓ RAG pipeline setup complete!')
        print()
        return True
        
    except Exception as e:
        print(f'✗ RAG setup failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run complete setup"""
    print()
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 20 + "Energy Advisor Agent Setup" + " " * 32 + "║")
    print("╚" + "=" * 78 + "╝")
    print()
    
    # Check if we're in the right directory
    if not os.path.exists('models/energy.py'):
        print("✗ Error: Please run this script from the ecohome_starter/ directory")
        print("  cd ecohome_starter")
        print("  python setup.py")
        sys.exit(1)
    
    # Check for .env file
    if not os.path.exists('.env'):
        print("⚠ Warning: .env file not found")
        print("  Create a .env file with your API keys:")
        print("  VOCAREUM_API_KEY=your_key_here")
        print()
    
    # Run setup steps
    db_success = setup_database()
    rag_success = setup_rag()
    
    # Summary
    print("=" * 80)
    print("SETUP SUMMARY")
    print("=" * 80)
    print(f"Database Setup:    {'✓ Success' if db_success else '✗ Failed'}")
    print(f"RAG Pipeline:      {'✓ Success' if rag_success else '✗ Failed'}")
    print()
    
    if db_success and rag_success:
        print("✅ Setup complete! You can now:")
        print("   1. Run the agent interactively")
        print("   2. Execute 03_run_and_evaluate.ipynb to run tests")
        print()
        print("Quick test:")
        print("   python -c \"from tools import search_energy_tips; print(search_energy_tips.invoke({'query': 'EV charging', 'max_results': 1}))\"")
    else:
        print("⚠ Setup incomplete. Please check error messages above.")
        print("   Make sure all dependencies are installed:")
        print("   pip install -r requirements.txt")
    
    print("=" * 80)
    print()


if __name__ == "__main__":
    main()

