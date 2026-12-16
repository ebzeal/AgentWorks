# Django AI Employees

A Django proof-of-concept for an AC retailer, **CoolBreeze AC**. Customers can view their orders and chat about an order; staff can review stored conversations and the AI agent's activity. The support workflow is designed to use tools for order, refund, delivery, policy, and fraud-risk information before producing a reply.

> This is a development/demo project. See [Current implementation notes](#current-implementation-notes) for known wiring issues in the AI chat path.

## Features

- Django authentication with customer and staff access.
- Customer order list and order-detail pages, including refund history.
- Order-scoped support chat endpoint: `POST /support/chat/<order_id>/`.
- Persistent conversations, messages, and agent event logs.
- Staff dashboard and per-conversation transcript/activity view.
- Server-Sent Events (SSE) endpoint for live agent activity in the staff view.
- AI-agent workflow with support, manager, and fraud-risk roles.
- Tool interfaces for order details, refund history, delivery status, customer risk profiles, and policy lookup.
- ChromaDB/PyPDF knowledge-base utilities for the included refund, warranty, and FAQ PDFs.
- Demo and fraud-oriented data fixtures.

## Architecture

```mermaid
flowchart LR
    C[Customer browser] -->|Django templates + fetch| D[Django application]
    S[Staff browser] -->|Dashboard + EventSource/SSE| D

    D --> O[(MySQL)]
    D --> A[Support agent workflow]
    A --> T[Application tools]
    T --> O
    T --> TD[In-memory delivery data]
    T --> KB[(ChromaDB knowledge base)]
    KB --> PDF[Policy / FAQ PDFs]

    A --> M[Manager agent]
    M --> R[Risk agent]
    A -. Gemini adapter .-> G[Google GenAI]
    A -. LangChain path .-> L[Anthropic Claude]
```

### Support escalation flow

```mermaid
sequenceDiagram
    participant U as Customer
    participant W as Django chat view
    participant SA as Support agent
    participant T as Tools
    participant MA as Manager agent
    participant RA as Risk agent
    participant DB as MySQL
    participant SD as Staff dashboard

    U->>W: Send order question
    W->>DB: Create conversation and user message
    W->>SA: Invoke with order and user context
    SA->>T: Look up order/refund/delivery/policy facts
    T->>DB: Read order and refund data
    alt Refund decision needed
        SA->>MA: Escalate case summary
        MA->>RA: Assess fraud risk when needed
        RA->>T: Get customer risk profile
        RA-->>MA: Risk verdict
        MA-->>SA: Refund decision
    end
    SA->>DB: Persist activity log and final reply
    SA-->>W: Reply
    W-->>U: JSON response
    DB-->>SD: Transcript and activity history
```

## Technologies

| Area | Technologies in this repository |
| --- | --- |
| Language/runtime | Python 3.13 (`.python-version` specifies 3.13.1) |
| Web framework | Django 6.1.3, Django templates, Django authentication and admin |
| Database | MySQL through `mysqlclient`; Django is configured for MySQL |
| AI/agents | Google GenAI SDK, Anthropic SDK, LangChain, LangGraph |
| Retrieval | ChromaDB, PyPDF |
| Live updates | Server-Sent Events using `StreamingHttpResponse` and browser `EventSource` |
| UI | HTML, JavaScript Fetch API, Bootstrap 5.3 via CDN |
| Configuration/deployment | python-decouple, Gunicorn, WhiteNoise listed in dependencies |

Pinned package versions are in [`requirements.txt`](requirements.txt).

## Project layout

```text
django_ai_employees/
├── django_ai_employees_main/ # Django settings, root URLs, WSGI/ASGI
├── orders/                   # Product, order, and refund models/pages/fixtures
├── support/                  # Chat, agents, tools, logs, SSE, RAG utilities
│   └── documents/            # Refund policy, warranty policy, product FAQ PDFs
├── templates/                # Login, customer portal, staff dashboard templates
├── Resources/                # Reference assets and presentations (ignored by Git)
├── chroma_db/                # Local persistent ChromaDB files
├── requirements.txt
└── manage.py
```

## Data model

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    PRODUCT ||--o{ ORDER : appears_in
    USER ||--o{ REFUND_REQUEST : submits
    ORDER ||--o{ REFUND_REQUEST : has
    USER ||--o{ CONVERSATION : owns
    ORDER ||--o{ CONVERSATION : concerns
    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ AGENT_LOG : records

    USER {
        int id PK
        string username
    }
    PRODUCT {
        int id PK
        string name
        decimal price
        boolean in_stock
    }
    ORDER {
        int id PK
        string product_name
        decimal amount
        string status
        string carrier
        string tracking_number
    }
    REFUND_REQUEST {
        int id PK
        string reason
        string status
    }
    CONVERSATION {
        int id PK
        datetime created_at
    }
    MESSAGE {
        int id PK
        string role
        text content
    }
    AGENT_LOG {
        int id PK
        string event_type
        text message
    }
```

## Getting started

### Prerequisites

- Python 3.13
- A running MySQL server and an empty database
- API credentials appropriate to the agent implementation you enable

### 1. Install dependencies

```bash
git clone <repository-url>
cd django_ai_employees

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the repository root. `django_ai_employees_main/settings.py` reads the first seven variables below. The final two are also required if using the LangChain/Anthropic implementation in `support/langchain_agents.py`.

```dotenv
SECRET_KEY=replace-with-a-development-secret
DEBUG=True

DB_NAME=django_ai_employees
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306

GEMINI_API_KEY=your_google_ai_api_key
GEMINI_MODEL=your_gemini_model_name

# Required by support/langchain_agents.py, but not yet exposed in settings.py
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_MODEL=your_claude_model_name
```

Do not commit `.env`; it is ignored by Git.

### 3. Migrate and load demo data

```bash
python manage.py migrate
python manage.py loaddata orders/fixtures/demo_data.json
```

The fixture includes customer and staff records plus sample products, orders, and refunds. The login page documents the demo customer as `rathan` / `demo1234`.

### 4. Run the development server

```bash
python manage.py runserver
```

Open:

- Customer login: <http://127.0.0.1:8000/login/>
- Customer orders: <http://127.0.0.1:8000/orders/> (after login)
- Staff dashboard: <http://127.0.0.1:8000/support/dashboard/> (staff users only)
- Django admin: <http://127.0.0.1:8000/admin/>

## Routes

| Route | Access | Purpose |
| --- | --- | --- |
| `/login/`, `/logout/` | Public/authenticated | Django session login and logout |
| `/orders/` | Authenticated | Current user's orders |
| `/orders/<order_id>/` | Order owner | Order detail, refunds, and support-chat UI |
| `/support/chat/<order_id>/` | Order owner | JSON chat endpoint |
| `/support/dashboard/` | Staff | Conversation list |
| `/support/dashboard/<conversation_id>/` | Staff | Transcript and agent activity |
| `/support/dashboard/stream/<conversation_id>/` | Currently not staff-protected | SSE stream for conversation activity |
| `/admin/` | Staff | Django admin |

## Knowledge base

`support/rag.py` can read PDFs in `support/documents/`, split their text into roughly 500-character chunks, and store/query them in the local `chroma_db` collection named `coolbreeze_docs`.

To populate the collection, invoke `load_documents()` from a Django shell:

```bash
python manage.py shell
```

```python
from support.rag import load_documents
load_documents()
```

The current application tool wrapper returns an empty result because its call to the RAG search function is commented out. Populate the database and reconnect that wrapper before relying on policy answers.

## Current implementation notes

This README describes both implemented code paths and their current integration state:

- `support/agents.py` contains a custom adapter that presents Google Gemini responses through an Anthropic-like tool-use interface. It defines the support, manager, and risk loops.
- `support/langchain_agents.py` contains the path the chat view intends to use: LangChain `create_agent`, Claude via `ChatAnthropic`, LangGraph's in-memory checkpointer, and event logging/SSE publishing.
- The active `chat` view calls `run_support_agent_langchain` but does not import it; its import is commented out. It also calls `publish` while that import is commented out. As written, a chat request will fail until those imports are restored (or the view is wired to the Gemini implementation).
- `langchain_agents.py` accesses `settings.ANTHROPIC_API_KEY` and `settings.ANTHROPIC_MODEL`, but the current settings module only defines the Gemini settings. Add those settings before using this path.
- `support/tools.py` uses `timedelta` in `get_customer_risk_profile` without importing it.
- The message-role model and its migration differ (`agent` in the model versus `assistant` in migration `0002`); run migrations and reconcile this before changing the chat workflow.
- SSE subscribers are held in process memory. This is suitable for a single development process, not multi-worker or distributed deployment.
- `Procfile` references `dj_ai_employee_main.wsgi`, while the actual Django package is `django_ai_employees_main`; update it before deploying with Gunicorn.

## Tests

The `orders` and `support` apps include Django test modules, but they currently contain no test cases. Run the test command when tests are added:

```bash
python manage.py test
```

## Security and production

- Keep `SECRET_KEY`, database passwords, and AI-provider keys out of source control.
- Set `DEBUG=False` and configure `ALLOWED_HOSTS` for production.
- Protect the SSE endpoint with staff authorization if it exposes customer conversation data.
- Replace the in-memory event queue with a shared broker or durable realtime service for multiple processes.
- Configure static-file serving, a production database, and a corrected Gunicorn target before deployment.
