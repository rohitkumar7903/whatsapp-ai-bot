# WhatsApp AI Customer Support Chatbot

A production-ready AI chatbot that handles customer queries on WhatsApp using LLMs (GPT-4), LangChain for memory, Pinecone for semantic search (RAG), and n8n for human agent escalation.

---

## Architecture

```
Customer (WhatsApp)
       ↓
Meta WhatsApp Business API
       ↓
FastAPI Webhook (main.py)
       ↓
┌──────────────────────────┐
│   Escalation Router      │  → n8n → Slack / Email / CRM
│   (bot/router.py)        │
└──────────────────────────┘
       ↓ (non-escalated)
┌──────────────────────────┐
│   LangChain Chain        │
│   (bot/llm_chain.py)     │
│                          │
│  ┌─────────────────────┐ │
│  │ ConversationMemory  │ │  ← remembers last 5 turns per user
│  └─────────────────────┘ │
│  ┌─────────────────────┐ │
│  │ Pinecone RAG        │ │  ← semantic search over FAQs
│  └─────────────────────┘ │
│  ┌─────────────────────┐ │
│  │ GPT-4o-mini (LLM)   │ │  ← generates final answer
│  └─────────────────────┘ │
└──────────────────────────┘
       ↓
Reply sent back via WhatsApp API
```

---

## Project Structure

```
whatsapp-ai-bot/
├── main.py                      # FastAPI app + webhook handler
├── bot/
│   ├── __init__.py
│   ├── whatsapp.py              # WhatsApp API helpers
│   ├── llm_chain.py             # LangChain + memory + RAG chain
│   ├── rag.py                   # Pinecone ingestion & retrieval
│   └── router.py                # Escalation logic
├── data/
│   └── faqs.json                # Your product FAQ database
├── scripts/
│   ├── ingest_faqs.py           # CLI tool to upload FAQs to Pinecone
│   └── test_bot.py              # Local chat tester (no WhatsApp needed)
├── tests/
│   └── test_bot.py              # Pytest unit tests
├── n8n_escalation_workflow.json # Import this into n8n
├── .env.example                 # Environment variables template
├── requirements.txt
└── README.md
```

---

## Setup Guide

### Step 1 — Clone and install

```bash
git clone <your-repo-url>
cd whatsapp-ai-bot

python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### Step 2 — Configure environment

```bash
cp .env.example .env
# Edit .env with your real API keys
```

Required keys:
| Key | Where to get it |
|-----|----------------|
| `WHATSAPP_TOKEN` | Meta Developer Console → WhatsApp → API Setup |
| `PHONE_NUMBER_ID` | Meta Developer Console → WhatsApp → API Setup |
| `VERIFY_TOKEN` | Any secret string you choose |
| `OPENAI_API_KEY` | platform.openai.com |
| `PINECONE_API_KEY` | app.pinecone.io |

### Step 3 — Set up Pinecone

1. Create a free account at [app.pinecone.io](https://app.pinecone.io)
2. Create an index named `faqs-index` with dimension `1536` and metric `cosine`
3. Run the ingestion script:

```bash
python scripts/ingest_faqs.py

# Test retrieval:
python scripts/ingest_faqs.py --query "how do I return a product"
```

### Step 4 — Set up WhatsApp Business API

1. Go to [developers.facebook.com](https://developers.facebook.com)
2. Create an App → Business type
3. Add **WhatsApp** product
4. Note your **Phone Number ID** and **Access Token** from API Setup
5. Add them to your `.env` file

### Step 5 — Start the server

```bash
# Start FastAPI
uvicorn main:app --reload --port 8000

# In a new terminal, expose to internet for WhatsApp:
ngrok http 8000
```

### Step 6 — Register the webhook

1. Copy the ngrok HTTPS URL (e.g. `https://abc123.ngrok.io`)
2. Go to Meta Developer Console → WhatsApp → Configuration
3. Set Webhook URL to: `https://abc123.ngrok.io/webhook`
4. Set Verify Token to the value in your `.env` (`VERIFY_TOKEN`)
5. Click **Verify and Save**
6. Subscribe to the `messages` webhook field

### Step 7 — Set up n8n escalation workflow

```bash
# Install and start n8n
npx n8n
# Opens at http://localhost:5678
```

1. In n8n, click **Import** and load `n8n_escalation_workflow.json`
2. Configure the Slack node with your Bot Token
3. Activate the workflow
4. Set `N8N_ESCALATION_WEBHOOK=http://localhost:5678/webhook/escalate` in `.env`

---

## Testing

### Test locally (no WhatsApp needed)

```bash
python scripts/test_bot.py
```

This runs an interactive chat in your terminal — great for testing responses.

### Run unit tests

```bash
pytest tests/ -v
```

---

## Customizing Your FAQs

Edit `data/faqs.json` — each entry has:
```json
{
  "category": "returns",
  "question": "What is your return policy?",
  "answer": "Full refund within 30 days of purchase."
}
```

After editing, re-ingest:
```bash
python scripts/ingest_faqs.py
```

---

## Adding More LLMs

To use **Claude (Anthropic)**:
1. Uncomment `# anthropic==0.29.0` in `requirements.txt`
2. Add `ANTHROPIC_API_KEY` to `.env`
3. In `bot/llm_chain.py`, replace `ChatOpenAI` with:
```python
from langchain_anthropic import ChatAnthropic
llm = ChatAnthropic(model="claude-3-haiku-20240307", temperature=0.3)
```

To use **Google Gemini**:
1. Uncomment `# google-generativeai` in `requirements.txt`
2. In `bot/llm_chain.py`:
```python
from langchain_google_genai import ChatGoogleGenerativeAI
llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.3)
```

---

## Running in Production

For production deployment:

```bash
# Use multiple workers
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# Or with gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

Use a proper HTTPS domain (not ngrok) by deploying to:
- **Railway** / **Render** / **Fly.io** (easiest)
- **AWS EC2** + **Nginx** + **Certbot**
- **Google Cloud Run** (serverless)

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Webhook verification fails | Check `VERIFY_TOKEN` matches exactly in `.env` and Meta Console |
| No reply sent | Check `WHATSAPP_TOKEN` is valid (tokens expire every 24h in test mode) |
| Pinecone errors | Verify `PINECONE_API_KEY` and index name match |
| n8n not receiving escalations | Make sure n8n workflow is **activated** and URL is correct |
| Memory not persisting | Sessions reset on server restart — use Redis for persistent memory |
