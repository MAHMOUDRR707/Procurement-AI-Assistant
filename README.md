# git init

An AI-powered conversational assistant that helps procurement professionals query and analyze procurement data from the State of California using natural language.

##  Features

- **Natural Language Interface**: Ask questions about procurement data in plain English
- **Intelligent Query Generation**: Automatically converts questions into MongoDB queries
- **Multiple Query Types**: Supports various procurement-related queries including:
  - Total orders in a specific time period
  - Highest spending quarter in a fiscal year
  - Most frequently ordered line items
  - Top vendor spending analysis
- **Interactive Chat UI**: User-friendly Streamlit-based conversational interface
- **Robust Data Handling**: Flexible schema mapping to handle different data formats

##  Prerequisites

- Docker and Docker Compose
- Python 3.9+
- Groq API key (or other LLM provider API key)
- MongoDB credentials (or defaults will be used)

##  Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/MAHMOUDRR707/Procurement-AI-Assistant.git
cd task
```

### 2. Set Up Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# MongoDB Configuration
MONGO_ROOT_USERNAME=admin
MONGO_ROOT_PASSWORD=your_password
MONGO_PORT=8006
MONGO_DB_NAME=ca_procurement
MONGO_DB_COLL=purchases

# LLM Configuration
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
MODEL_NAME=llama-3.1-8b-instant

# Schema Configuration (adjust based on your CSV structure)
DATE_FIELD=Creation Date
AMOUNT_FIELD=Total Price
DESC_FIELD=Item Description
VENDOR_FIELD=Supplier Name
DATE_FORMAT=%m/%d/%Y
CURRENCY_SYMBOL=$
```
## 3. Download the data 
 Download csv file from `Kaggle` and put it in data directory with name `PURCHASEORDERDATAEXTRACT2012-2015_0.csv`

### 4. Start MongoDB and Import Data

```bash
chmod +x start.sh
source .env  # Load environment variables
./start.sh
```



This will:
- Start MongoDB and Mongo Express containers
- Copy the CSV file into the container
- Import the data into MongoDB

### 4. Install Python Dependencies

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Run the Application

Start the Streamlit chat interface:

```bash
streamlit run streamlit_app.py
```



##  Project Structure

```
task/
├── config/
│   └── config.yaml          # Configuration file with environment variable placeholders
├── data/
│   └── PURCHASEORDERDATAEXTRACT2012-2015_0.csv  # Source data
├── src/
│   ├── agent/
│   │   └── router.py        # LLM planner and query executor
|   |
|   ├── eval/
|   |   └── test_queries.py  # contains examples to be tested
│   ├── tools/
│   │   ├── mongo_templates.py  # MongoDB aggregation pipeline templates
│   │   └── query_runner.py     # MongoDB query execution wrapper
│   ├── config.py            # Configuration loading and validation
│   ├── class_types.py        # Data classes for configuration
│   ├── db.py                 # MongoDB client initialization
├── docker-compose.yaml       # MongoDB and Mongo Express setup
├── streamlit_app.py          # Main Streamlit chat interface
├── start.sh                  # Setup script (Linux/Mac)
├── start.ps1                 # Setup script (Windows)
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## 🧪 Testing

Run the evaluation script to test with sample queries:

```bash
python src/smoke_agent.py
```

This will test the following queries:
- "How many orders in July 2022?"
- "Which quarter had the highest spending in 2021?"
- "Top 5 most frequent line items last year"
- "Show top 10 vendor spend between 2022-01-01 and 2022-12-31"

## 💡 Example Queries

The assistant can handle various types of queries:

- **Time-based queries**: "How many orders were created in July 2022?"
- **Spending analysis**: "Which quarter had the highest spending in 2021?"
- **Frequency analysis**: "What are the top 10 most frequently ordered line items?"
- **Vendor analysis**: "Show me the top vendors by spending in 2022"

##  Configuration

The application uses a flexible configuration system:

1. **config/config.yaml**: Contains configuration templates with environment variable placeholders
2. **.env file**: Contains actual values for environment variables
3. **Schema mapping**: Configure field names to match your CSV structure

Adjust the schema fields in `config/config.yaml` or via environment variables if your CSV has different column names.

##  Troubleshooting

### MongoDB Connection Issues

- Ensure Docker containers are running: `docker ps`
- Check MongoDB is accessible: `docker exec -it ca-mongo mongosh -u admin -p`
- Verify port mapping matches your configuration

### LLM API Issues

- Verify your API key is set correctly in `.env`
- Check API rate limits and quotas
- Ensure the model name matches your provider's available models

### Data Import Issues

- Verify the CSV file exists in `data/` directory
- Check CSV headers match your schema configuration
- Review import logs: `docker logs ca-mongo`
- If queries return zero results, verify field names in `config/config.yaml` match your CSV column names exactly (including spaces)
- Default schema expects: `Creation Date`, `Total Price`, `Item Description`, `Supplier Name` with date format `%m/%d/%Y`

##  Architecture

The application follows a clean architecture:

1. **LLM Planner**: Uses Groq/LLM to interpret user queries and generate function calls
2. **Query Templates**: Pre-defined MongoDB aggregation pipelines for different query types
3. **Executor**: Executes queries and formats responses
4. **Chat Interface**: Streamlit-based UI for user interaction

## Contributing

This is an assessment project. Feel free to extend it with:
- Additional query types
- Better error handling
- More sophisticated LLM prompts
- Advanced data visualization
- Multi-turn conversation support



## Acknowledgments

- Dataset: California State Procurement Data (Kaggle)
- Built with Streamlit, Groq, and MongoDB

