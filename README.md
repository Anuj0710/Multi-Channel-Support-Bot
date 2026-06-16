# Multi-Channel Customer Support Bot — LangChain

A production-grade customer support bot that handles **Live Chat, Email, WhatsApp, and Tickets** using LangChain's RouterChain, sliding-window session memory, and full CRM integration.

---

## Architecture

```
Inbound Message (any channel)
        │
        ▼
 ChannelNormalizer          ← strips email headers, WhatsApp emoji, ticket prefixes
        │
        ▼
 SessionMemoryStore         ← loads ConversationBufferWindowMemory (k=10 turns)
        │
        ▼
 CRMClient.get_context()    ← fetches customer, orders, tickets asynchronously
        │
        ▼
 LLMRouterChain             ← classifies intent via GPT-4o
   ┌────┴──────────────────────────────────┐
   │                                       │
order_status    refund    tech_support    general
   chain         chain       chain         chain
   │              │
   │         CRM Tool calls (create_refund_request, update_ticket)
   │
   └──────────────────────────┐
                              ▼
                   Response + metadata
                              │
                              ▼
                   Memory.save_context()
                              │
                              ▼
                      Final response dict
```

---

## Quickstart

### 1. Install
```bash
pip install -r requirements.txt
```

### 2. Configure
```bash
cp .env.example .env
# Set HUGGINGFACE_API_KEY (Can Use Other LLMS), REDIS_URL (optional), TWILIO_* creds
```

### 3. Run
```bash
uvicorn support_bot.server:app --reload --port 8000
```

---

## Key Design Decisions

### RouterChain
The `LLMRouterChain` classifies each message into one of four intents using a structured JSON prompt. It receives both the raw message and the CRM context, so it can make smarter routing decisions (e.g. if a customer asks "what's happening?" and CRM shows an open refund ticket, route to `refund` not `general`).

### Memory Strategy
- **Per-session**: `ConversationBufferWindowMemory(k=10)` keeps the last 10 turns in RAM (or Redis in production).
- **Why window, not full buffer**: Support conversations are bounded. A window prevents prompt bloat while retaining enough context for multi-turn flows like "yes, proceed with the refund" referring to a refund mentioned 3 turns ago.
- **Production**: Swap `SessionMemoryStore` for `RedisSessionMemoryStore` in `memory/session_store.py` — zero code changes in the chains.

### CRM Integration
The `CRMClient` is an async interface with a mock backend. In production:
- `get_context()` → Salesforce SOQL via `simple-salesforce`
- `create_refund_request()` → Zendesk ticket creation API
- `send_notification()` → Twilio (SMS/WhatsApp) or SendGrid (email)

Chains receive CRM data as a plain dict injected into the prompt — no direct SDK imports inside chains, making testing trivial.

### CRM Tools (for Agent-style chains)
`crm_tools.py` wraps CRM operations as `StructuredTool` objects. The refund chain uses these to actually mutate CRM state (create tickets) when the customer confirms — not just inform.

### Channel Normalizer
Email arrives with headers and quoted threads. WhatsApp has emoji prefixes. Tickets have structured metadata fields. The normalizer strips all of this before the message enters the LLM pipeline, keeping prompts clean.

---

## API Endpoints

| Method | Path | Use |
|--------|------|-----|
| `POST` | `/message` | Email, Ticket (single-turn REST) |
| `WS`   | `/ws/{session_id}` | Live Chat, WhatsApp (streaming) |
| `POST` | `/webhook/whatsapp` | Twilio inbound webhook |
| `POST` | `/webhook/email` | SendGrid inbound parse webhook |
| `GET`  | `/health` | Liveness + active session count |

---

## Example REST Call

```bash
curl -X POST http://localhost:8000/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Where is my order? I need it urgently.",
    "channel": "chat",
    "session_id": "sess_7f3a",
    "customer_id": "CUST-001"
  }'
```

Response:
```json
{
  "session_id": "sess_7f3a",
  "channel": "chat",
  "intent": "order_status",
  "response": "Hi Priya! Your MacBook Air M3 (ORD-44821) has been shipped and is expected by June 3rd ...",
  "crm_used": true
}
```

---

## Extending

**Add a new channel** (e.g. Slack):
1. Add a normalizer method in `channels/normalizer.py`
2. Add `"slack"` to the `Literal` type in `server.py`
3. Add a `/webhook/slack` endpoint — done.

**Add a new intent** (e.g. `loyalty_points`):
1. Add the intent to the router prompt in `bot.py`
2. Create `chains/loyalty_chain.py` following the same pattern
3. Register it in `bot._build_chains()`

**Swap the LLM**:
Replace `ChatHUggingFace` with `ChatOpenAI`,`ChatAnthropic`, `ChatMistralAI`, etc. — all chains use the injected `llm` object.
