# Juris-AI

**Enterprise-Grade Legal Research & Drafting AI System with Zero-Trust Citation Protocol**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

Juris-AI is a high-precision legal research and drafting agent designed to solve the critical challenge of Generative AI in law: **hallucination**. It is not merely a chatbot; it is a sophisticated Retrieval-Augmented Generation (RAG) system architected for unverifiable accuracy.

### Key Features

- **Zero-Trust Citation Protocol** - Every citation must be validated against internal databases. If it can't cite it, it won't write it.
- **Hybrid Search Pipeline** - Combines dense semantic search (Pinecone) with sparse keyword matching (BM25/Elasticsearch)
- **Cross-Encoder Reranking** - Cohere Rerank 3.5 improves retrieval quality by up to 48%
- **Multi-Agent Architecture** - LangGraph-powered specialized agents for research, drafting, review, and compliance
- **Human-in-the-Loop** - Configurable thresholds for compliance review and high-value decisions
- **Email Processing** - Native EML/MSG intake with thread tracking and automated responses

## Architecture

View the comprehensive architecture documentation: [JURIS-AI-ARCHITECTURE.html](./architecture/JURIS-AI-ARCHITECTURE.html)

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Layer                              │
│     Web App │ Email Gateway │ REST API │ SDK                    │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                    API Gateway & Security                        │
│         Kong │ JWT Auth │ Rate Limiter │ AWS WAF                │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                  Agent Orchestration (LangGraph)                 │
│   Research Agent │ Drafting Agent │ Citation Agent │ Compliance │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                      RAG Core Engine                             │
│    Hybrid Search │ Pinecone │ Cohere Rerank │ Context Builder   │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                        LLM Layer                                 │
│         Fine-tuned Llama 3.1 70B │ Claude Opus 4.1              │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                     Validation Layer                             │
│   Citation Validator │ Fact Checker │ Human Arbiter │ Quality   │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

### Backend
- Python 3.11+
- FastAPI 0.109+
- Pydantic v2
- SQLAlchemy 2.0
- Celery + Redis

### AI/ML
- LangChain / LangGraph
- Anthropic SDK (Claude)
- vLLM (Llama serving)
- Cohere SDK (reranking)
- Pinecone Client

### Data Layer
- PostgreSQL 15+ (pgvector)
- Redis Cluster
- Pinecone Serverless
- Elasticsearch

### AWS Services
- Lambda + API Gateway
- ECS Fargate
- SageMaker / Bedrock
- RDS, ElastiCache, S3

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis
- Docker (optional)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/pbulbule13/juris-ai.git
cd juris-ai
```

2. Create a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -e ".[dev]"
```

4. Copy environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Run database migrations:
```bash
alembic upgrade head
```

6. Start the development server:
```bash
uvicorn juris_ai.api.main:app --reload
```

### Configuration

Key environment variables:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/juris_ai

# Redis
REDIS_URL=redis://localhost:6379/0

# Pinecone
PINECONE_API_KEY=your-api-key
PINECONE_INDEX_NAME=juris-ai-legal

# Cohere
COHERE_API_KEY=your-api-key

# Anthropic
ANTHROPIC_API_KEY=your-api-key

# AWS
AWS_REGION=us-east-1
S3_BUCKET_DOCUMENTS=juris-ai-documents
```

## Project Structure

```
juris-ai/
├── src/juris_ai/
│   ├── api/              # FastAPI application
│   ├── agents/           # LangGraph agents
│   ├── rag/              # RAG pipeline
│   ├── llm/              # LLM integrations
│   ├── citations/        # Citation validation
│   ├── documents/        # Document processing
│   ├── email/            # Email handling
│   ├── core/             # Core utilities
│   ├── db/               # Database layer
│   └── schemas/          # Pydantic schemas
├── airflow/              # Airflow DAGs
├── infrastructure/       # Terraform & Docker
├── tests/                # Test suites
└── docs/                 # Documentation
```

## API Endpoints

### Chat
- `POST /api/v1/chat` - Send message and receive AI response
- `GET /api/v1/chat/conversations` - List conversations
- `GET /api/v1/chat/conversations/{id}` - Get conversation details

### Documents
- `POST /api/v1/documents/upload` - Upload document
- `POST /api/v1/documents/search` - Semantic search
- `GET /api/v1/documents/{id}/status` - Processing status

### Citations
- `POST /api/v1/citations/validate` - Validate single citation
- `POST /api/v1/citations/validate/bulk` - Bulk validation
- `POST /api/v1/citations/lookup` - Find citations

## Development

### Running Tests
```bash
pytest
```

### Code Quality
```bash
# Linting
ruff check .

# Formatting
black .

# Type checking
mypy .
```

### Docker
```bash
docker-compose up -d
```

## Deployment

See [PLAN.md](./PLAN.md) for detailed deployment phases.

### AWS Architecture
- **API Layer**: Lambda + API Gateway (serverless, cost-effective)
- **Agent Workers**: ECS Fargate Spot (70% cost savings)
- **ML Inference**: SageMaker + Bedrock
- **Database**: RDS PostgreSQL Multi-AZ
- **Cache**: ElastiCache Redis Cluster

## Comparison with Competitors

| Feature | Juris-AI | Harvey AI | CoCounsel |
|---------|----------|-----------|-----------|
| Citation Validation | Zero-Trust Protocol | N/A | Partial |
| Hybrid Search | Dense + Sparse + Rerank | Hybrid | RAG |
| Open Source LLM | Llama 3.1 70B | GPT-4 | Claude |
| Human-in-Loop | Configurable | Limited | Limited |
| Email Integration | Native | API only | API only |

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

## Contact

For questions or support, please open an issue on GitHub.

---

**Juris-AI** - Enterprise Legal AI Platform
*Built with FastAPI, LangGraph, Pinecone, Claude, and AWS*
