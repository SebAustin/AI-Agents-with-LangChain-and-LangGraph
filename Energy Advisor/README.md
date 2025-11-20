# EcoHome Energy Advisor

An AI-powered energy optimization agent that helps customers reduce electricity costs and environmental impact through personalized recommendations.

## ✅ Project Status: COMPLETE

All project requirements have been implemented and are ready for testing and evaluation.

## Project Overview

EcoHome is a smart-home energy start-up that helps customers with solar panels, electric vehicles, and smart thermostats optimize their energy usage. The Energy Advisor agent provides personalized recommendations about when to run devices to minimize costs and carbon footprint.

## 📚 Documentation

- **[SETUP_INSTRUCTIONS.md](SETUP_INSTRUCTIONS.md)** - Comprehensive setup and execution guide
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Technical implementation details
- **[PROJECT_COMPLETE.md](PROJECT_COMPLETE.md)** - Project completion checklist and quick start

### Key Features

- **Weather Integration**: Uses weather forecasts to predict solar generation
- **Dynamic Pricing**: Considers time-of-day electricity prices for cost optimization
- **Historical Analysis**: Queries past energy usage patterns for personalized advice
- **RAG Pipeline**: Retrieves relevant energy-saving tips and best practices
- **Multi-device Optimization**: Handles EVs, HVAC, appliances, and solar systems
- **Cost Calculations**: Provides specific savings estimates and ROI analysis

## Project Structure

```
ecohome_starter/
├── models/
│   ├── __init__.py
│   └── energy.py              # Database models for energy data
├── data/
│   └── documents/
│       ├── tip_device_best_practices.txt
│       ├── tip_energy_savings.txt
│       ├── tip_hvac_optimization.txt                  # NEW
│       ├── tip_smart_home_automation.txt             # NEW
│       ├── tip_renewable_energy_integration.txt      # NEW
│       ├── tip_seasonal_energy_management.txt        # NEW
│       └── tip_energy_storage_optimization.txt       # NEW
├── agent.py                   # Main Energy Advisor agent
├── tools.py                   # Agent tools (weather, pricing, database, RAG)
├── requirements.txt           # Python dependencies
├── 01_db_setup.ipynb         # Database setup and sample data
├── 02_rag_setup.ipynb        # RAG pipeline setup
├── 03_run_and_evaluate.ipynb # Agent testing and evaluation
├── run_setup.py              # Automated setup script
├── SETUP_INSTRUCTIONS.md     # Comprehensive setup guide
├── IMPLEMENTATION_SUMMARY.md # Technical implementation details
├── PROJECT_COMPLETE.md       # Project completion checklist
└── README.md                 # This file
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

Create a `.env` file with your API keys:

```bash
VOCAREUM_API_KEY=your_vocareum_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

### 3. Run the Notebooks

Execute the notebooks in order:

1. **01_db_setup.ipynb** - Set up the database and populate with sample data (2,550+ records)
2. **02_rag_setup.ipynb** - Configure the RAG pipeline for energy tips (7 documents, ~300+ chunks)
3. **03_run_and_evaluate.ipynb** - Test and evaluate the agent (13 comprehensive test cases)

**Alternative**: Run the automated setup script:
```bash
python3 run_setup.py
```

## Agent Capabilities

### Tools Available (7 Implemented)

1. **get_weather_forecast**: Weather predictions with solar irradiance (OpenWeatherMap API + mock fallback)
2. **get_electricity_prices**: Time-of-use pricing with peak/off-peak/super-off-peak rates
3. **query_energy_usage**: Historical consumption data by device type and date range
4. **query_solar_generation**: Solar production history with weather correlation
5. **get_recent_energy_summary**: Quick summaries with device breakdown
6. **search_energy_tips**: RAG-based retrieval from 7 comprehensive documents
7. **calculate_energy_savings**: Savings calculations with ROI analysis

### Example Questions

The Energy Advisor can answer questions like:

- "When should I charge my electric car tomorrow to minimize cost and maximize solar power?"
- "What temperature should I set my thermostat on Wednesday afternoon if electricity prices spike?"
- "Suggest three ways I can reduce energy use based on my usage history."
- "How much can I save by running my dishwasher during off-peak hours?"

## Database Schema

### Energy Usage Table
- `timestamp`: When the energy was consumed
- `consumption_kwh`: Amount of energy used
- `device_type`: Type of device (EV, HVAC, appliance)
- `device_name`: Specific device name
- `cost_usd`: Cost at time of usage

### Solar Generation Table
- `timestamp`: When the energy was generated
- `generation_kwh`: Amount of solar energy produced
- `weather_condition`: Weather during generation
- `temperature_c`: Temperature at time of generation
- `solar_irradiance`: Solar irradiance level

## Learning Objectives

This project helps students learn:

1. **Database Design**: Creating schemas for energy management systems
2. **API Integration**: Working with external weather and pricing APIs
3. **RAG Implementation**: Building retrieval-augmented generation pipelines
4. **Agent Development**: Creating intelligent agents with tool usage
5. **Evaluation Methods**: Testing and measuring agent performance
6. **Energy Optimization**: Understanding smart home energy management

## Key Technologies

- **LangChain**: Agent framework and tool integration
- **LangGraph**: Agent orchestration and workflow
- **ChromaDB**: Vector database for document retrieval
- **SQLAlchemy**: Database ORM and management
- **OpenAI**: LLM and embeddings
- **SQLite**: Local database storage

## Evaluation Framework

The agent is evaluated on 7 comprehensive metrics:

### Response Quality (4 metrics, 0-100 each)
- **Accuracy**: Correct information, calculations, and data citations
- **Relevance**: How well the response addresses the question
- **Completeness**: Coverage of all important aspects with action items
- **Usefulness**: Actionability, specific values, and quantified benefits

### Tool Usage (3 metrics, 0-100 each)
- **Tool Appropriateness**: Were the right tools selected?
- **Tool Completeness**: Were all necessary tools used?
- **Tool Efficiency**: No unnecessary redundancy?

All evaluations include detailed feedback and improvement recommendations.

## Quick Start

1. **Install dependencies**: `pip install -r requirements.txt`
2. **Create .env file**: Add `VOCAREUM_API_KEY=your_key`
3. **Run setup**: `python3 run_setup.py` (or run notebooks 01-02)
4. **Test agent**: Open and run `03_run_and_evaluate.ipynb`
5. **Review results**: Check evaluation report and metrics

For detailed instructions, see [SETUP_INSTRUCTIONS.md](SETUP_INSTRUCTIONS.md)

## Project Highlights

- ✅ **7 comprehensive energy-saving documents** (~18,000 words total)
- ✅ **7 fully implemented tools** with error handling and fallbacks
- ✅ **13 comprehensive test cases** covering diverse scenarios
- ✅ **7 evaluation metrics** with detailed feedback
- ✅ **2,550+ database records** (30 days of sample data)
- ✅ **~300+ vector embeddings** in ChromaDB
- ✅ **LangGraph ReAct agent** with multi-tool orchestration
- ✅ **Comprehensive documentation** (3 detailed guides)

## What's Included

All project requirements are complete:
- Database setup with sample data ✅
- RAG pipeline with vector store ✅
- External API integration (weather, pricing) ✅
- Agent with comprehensive system prompt ✅
- 10+ test cases (13 implemented) ✅
- Evaluation framework with metrics ✅
- Comprehensive documentation ✅

## License

This project is for educational purposes as part of the Udacity Agentic AI Engineer Nanodegree.
