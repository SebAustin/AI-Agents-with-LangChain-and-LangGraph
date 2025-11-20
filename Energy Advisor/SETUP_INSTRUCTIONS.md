# EcoHome Energy Advisor - Setup and Execution Instructions

## Overview

This document provides step-by-step instructions for setting up and running the Energy Advisor AI agent project.

## Prerequisites

### Python Version
- Python 3.9 or higher recommended
- Python 3.13 confirmed working

### Required Environment Variables

Create a `.env` file in the project root with the following variables:

```bash
# Required: Vocareum API Key for LangChain/OpenAI
VOCAREUM_API_KEY=your_vocareum_api_key_here

# Optional: OpenWeatherMap API Key (free tier available at https://openweathermap.org/api)
# If not provided, the system will use mock weather data
OPENWEATHERMAP_API_KEY=your_openweathermap_api_key_here

# Optional: EIA (Energy Information Administration) API Key
# If not provided, the system will use mock electricity pricing data
EIA_API_KEY=your_eia_api_key_here
```

### Installing Dependencies

Install all required packages:

```bash
cd ecohome_starter
pip install -r requirements.txt
```

Or if you prefer using a virtual environment:

```bash
cd ecohome_starter
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Setup Steps

### Step 1: Database Setup

Run the database setup notebook to initialize the SQLite database and populate it with sample data:

```bash
jupyter notebook 01_db_setup.ipynb
```

Or execute it from command line:

```bash
jupyter nbconvert --to notebook --execute --inplace 01_db_setup.ipynb
```

This will:
- Create `data/energy_data.db` SQLite database
- Create tables for energy usage and solar generation
- Populate with 30 days of sample data (2,160 energy usage records and ~390 solar generation records)

### Step 2: RAG Pipeline Setup

Run the RAG setup notebook to create the vector database:

```bash
jupyter notebook 02_rag_setup.ipynb
```

Or execute it from command line:

```bash
jupyter nbconvert --to notebook --execute --inplace 02_rag_setup.ipynb
```

This will:
- Load all 7 energy-saving tip documents from `data/documents/`
- Split documents into chunks (~300-400 chunks)
- Create embeddings using OpenAI
- Store in ChromaDB vector store at `data/vectorstore/`

**Note**: This step requires `VOCAREUM_API_KEY` to be set in your `.env` file.

### Step 3: Agent Testing and Evaluation

Run the evaluation notebook to test the agent and generate evaluation reports:

```bash
jupyter notebook 03_run_and_evaluate.ipynb
```

This will:
- Initialize the Energy Advisor agent with comprehensive system prompt
- Run 13 comprehensive test cases covering:
  - EV charging optimization
  - Thermostat settings during price spikes
  - Appliance scheduling
  - Solar power maximization
  - Pool pump scheduling
  - Historical usage analysis
  - Multi-device optimization
  - Cost savings calculations
  - HVAC seasonal settings
  - Peak demand emergencies
  - Solar-EV integration
  - Laundry scheduling
  - Baseline improvement recommendations
- Evaluate responses on 4 metrics (Accuracy, Relevance, Completeness, Usefulness)
- Evaluate tool usage on 3 metrics (Appropriateness, Completeness, Efficiency)
- Generate comprehensive evaluation report with strengths, weaknesses, and recommendations

## Alternative: Quick Setup Script

If you prefer not to use Jupyter notebooks, you can run the provided setup script:

```bash
python3 run_setup.py
```

This script will:
1. Set up the database with sample data
2. Create the RAG vector store
3. Display a summary of what was created

## Project Structure

```
ecohome_starter/
├── agent.py                    # Main Energy Advisor agent class
├── tools.py                    # Tool implementations (weather, pricing, database, RAG)
├── models/
│   └── energy.py              # Database models (EnergyUsage, SolarGeneration)
├── data/
│   ├── documents/             # Energy-saving tip documents (7 files)
│   ├── energy_data.db        # SQLite database (created by setup)
│   └── vectorstore/          # ChromaDB vector store (created by setup)
├── 01_db_setup.ipynb         # Database initialization notebook
├── 02_rag_setup.ipynb        # RAG pipeline setup notebook
├── 03_run_and_evaluate.ipynb # Agent testing and evaluation notebook
├── run_setup.py              # Alternative setup script
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation
```

## Energy-Saving Documents

The project includes 7 comprehensive energy-saving documents:

1. **tip_device_best_practices.txt** - Device-specific optimization (EV, appliances, HVAC, pool equipment)
2. **tip_energy_savings.txt** - General energy-saving strategies
3. **tip_hvac_optimization.txt** - Comprehensive HVAC system optimization
4. **tip_smart_home_automation.txt** - Smart home automation for energy efficiency
5. **tip_renewable_energy_integration.txt** - Solar panels, battery storage, and renewable energy
6. **tip_seasonal_energy_management.txt** - Season-specific optimization strategies
7. **tip_energy_storage_optimization.txt** - Battery and energy storage optimization

## Agent Capabilities

The Energy Advisor agent includes:

### Tools
1. `get_weather_forecast` - Weather forecasts with solar irradiance predictions
2. `get_electricity_prices` - Time-of-use electricity pricing data
3. `query_energy_usage` - Historical energy consumption by device type
4. `query_solar_generation` - Solar generation history and patterns
5. `get_recent_energy_summary` - Quick summaries of recent energy data
6. `search_energy_tips` - RAG-based retrieval of energy-saving tips
7. `calculate_energy_savings` - Calculate potential savings from optimizations

### Features
- Comprehensive error handling and logging
- Context-aware recommendations
- Multi-tool orchestration for complex queries
- Cost calculations and ROI analysis
- Weather-integrated solar predictions
- Time-of-use pricing optimization

## Evaluation Framework

The evaluation system includes:

### Response Evaluation Metrics
- **Accuracy** (0-100): Correctness of information and calculations
- **Relevance** (0-100): How well the response addresses the question
- **Completeness** (0-100): Coverage of all important aspects
- **Usefulness** (0-100): Actionability and practicality of recommendations

### Tool Usage Evaluation Metrics
- **Tool Appropriateness** (0-100): Were the right tools selected?
- **Tool Completeness** (0-100): Were all necessary tools used?
- **Tool Efficiency** (0-100): No unnecessary redundancy?

### Evaluation Report
- Overall scores across all test cases
- Per-metric statistics (mean, min, max, std dev)
- Strengths and weaknesses analysis
- Specific recommendations for improvement
- Individual test performance breakdown

## Testing the Agent

You can test the agent interactively in Python:

```python
from agent import Agent

# Initialize agent
agent = Agent(
    instructions="Your comprehensive system prompt...",
    model="gpt-4o-mini"
)

# Ask a question
response = agent.invoke(
    question="When should I charge my electric car tomorrow?",
    context="Location: San Francisco, CA"
)

# Get the final response
print(response["messages"][-1].content)

# See which tools were used
for msg in response["messages"]:
    if hasattr(msg, "tool_call_id"):
        print(f"Tool used: {msg.name}")
```

## Troubleshooting

### Issue: "VOCAREUM_API_KEY not found"
- Solution: Create a `.env` file in the project root with your API key

### Issue: "No module named 'sqlalchemy'"
- Solution: Run `pip install -r requirements.txt` to install dependencies

### Issue: Weather/pricing tools returning mock data
- This is expected if you don't have OpenWeatherMap or EIA API keys
- The agent will still work with realistic mock data
- To use real APIs, add the respective API keys to your `.env` file

### Issue: Vector store creation fails
- Ensure you have the `VOCAREUM_API_KEY` set in `.env`
- Check that all document files exist in `data/documents/`
- Try running the RAG setup notebook again

### Issue: Agent responses are slow
- This is normal for complex queries that use multiple tools
- Each tool call takes 1-3 seconds
- Complex questions may take 10-30 seconds total

## API Key Information

### Vocareum API Key (Required)
- Provided by your course/institution
- Used for LangChain/OpenAI LLM and embeddings

### OpenWeatherMap API Key (Optional)
- Free tier: https://openweathermap.org/api
- Provides real weather forecasts and solar irradiance data
- Without it, the system uses realistic mock data

### EIA API Key (Optional)
- Free tier: https://www.eia.gov/opendata/
- Provides real electricity pricing data
- Without it, the system uses realistic time-of-use pricing patterns

## Next Steps

After setup:

1. Run all test cases in `03_run_and_evaluate.ipynb`
2. Review the evaluation report
3. Experiment with your own questions
4. Modify the system prompt for different behaviors
5. Add more test cases to cover additional scenarios
6. Extend the tool set with additional capabilities

## Support

For issues or questions:
- Review the code comments in `agent.py` and `tools.py`
- Check the notebook markdown cells for guidance
- Refer to the LangGraph documentation: https://python.langchain.com/docs/langgraph

## License

This project is for educational purposes as part of the Agentic AI Engineer course.

