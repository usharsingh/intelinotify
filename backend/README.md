# IntelliNotify Backend

Automated website monitoring system with ML-based change classification.

## Setup

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Set up database:
```bash
# Create PostgreSQL database
createdb intellinotify

# Run migrations
alembic upgrade head
```

5. Download NLTK data:
```python
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"
```

## Running

Start the development server:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Testing

Run all tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=src --cov-report=html
```

Run property-based tests only:
```bash
pytest -m property
```

## Project Structure

```
backend/
├── src/
│   ├── api/              # FastAPI routes
│   ├── core/             # Core components (Scheduler, Scraper, etc.)
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic
│   └── utils/            # Utility functions
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── property/         # Property-based tests
├── config/               # Configuration files
└── alembic/              # Database migrations
```
