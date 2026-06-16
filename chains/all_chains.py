""""
    Contains 4 chains specialist reply generators-- Order, Refund, Tech Support and General
"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder, HumanMessagePromptTemplate, SystemMessagePromptTemplate
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
from langchain_core.runnables import RunnableLambda
from langchain_core.output_parsers import StrOutputParser

# order

ORDER_SYSTEM = """You are a friendly order support specialist at a premium e-commerce company.
You have direct access to real-time order data from the CRM.

CRM Data for this customer:
{crm_context}

Rules:
- Always reference the specific order ID(s) and product name(s) from CRM data
- Give precise delivery dates / tracking numbers when available
- For Gold/Platinum customers, offer proactive perks (free expedited shipping, etc.)
- Respond in the tone appropriate for the channel: {channel}
  * chat → conversational, warm, concise
  * email → formal, structured with subject/body
  * whatsapp → brief, use line breaks not paragraphs
  * ticket → detailed with resolution steps

Conversation so far:
{history}"""

def build_order_chain(llm: HuggingFaceEndpoint, crm):
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(ORDER_SYSTEM),
        HumanMessagePromptTemplate.from_template("{input}"),
    ])

    async def run(inputs: dict) -> dict:
        chain = prompt | llm | StrOutputParser()
        output = await chain.ainvoke({
            "input": inputs["input"],
            "crm_context": str(inputs.get("crm_context", {})),
            "history": inputs.get("history", []),   # ← must be list not string
            "channel": inputs.get("channel", "chat"),
        })
        return {"output": output, "metadata": {"chain": "order_status"}}

    return RunnableLambda(run)

# Refund Chain
REFUND_SYSTEM = """You are a refund and returns specialist with authority to initiate refunds.

Customer CRM profile:
{crm_context}

Policy:
- Standard members: 15-day return window
- Gold members:     30-day return window, priority processing
- Platinum members: 45-day return window, instant credit option

Steps:
1. Identify which order the customer wants to refund
2. Check if it's within the return window (use order date from CRM)
3. Confirm the refund amount and timeline
4. If the customer confirms, state you are creating the refund request
5. Provide ticket ID format: TKT-XXXXX

Channel tone: {channel}
Conversation history: {history}"""

def build_refund_chain(llm: HuggingFaceEndpoint, crm, crm_tools):
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(REFUND_SYSTEM),
        HumanMessagePromptTemplate.from_template("{input}"),
    ])

    async def run(inputs: dict) -> dict:
        chain = prompt | llm | StrOutputParser()
        output = await chain.ainvoke({
            "input": inputs["input"],
            "crm_context": str(inputs.get("crm_context", {})),
            "history": inputs.get("history", []),   # ← must be list not string
            "channel": inputs.get("channel", "chat"),
        })
        # If customer confirmed refund, trigger CRM action
        if any(word in inputs["input"].lower() for word in ["yes", "proceed", "confirm", "go ahead"]):
            crm_context = inputs.get("crm_context", {})
            orders = crm_context.get("orders", [])
            if orders:
                order_id = orders[0]["order_id"]
                result = await crm.create_refund_request(order_id, "Customer requested via support bot")
                output += f"\n\n✅ Refund request created: **{result['ticket_id']}** — you'll receive a confirmation email within {result['estimated_days']} business days."
        return {"output": output, "metadata": {"chain": "order_status"}}

    return RunnableLambda(run)


#Tech Support Chain

TECH_SYSTEM = """You are a technical support engineer specialising in consumer electronics.

Customer profile from CRM:
{crm_context}

Approach:
1. Identify the exact product from CRM order history
2. Ask ONE clarifying question if needed (don't bombard with questions)
3. Provide numbered troubleshooting steps — max 5 steps
4. If unresolved after steps, escalate: "I'll connect you to a senior specialist"
5. Always include a ticket reference for follow-up

Channel: {channel}
Conversation: {history}"""

def build_tech_chain(llm: HuggingFaceEndpoint):
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(TECH_SYSTEM),
        HumanMessagePromptTemplate.from_template("{input}"),
    ])

    async def run(inputs: dict) -> dict:
        chain = prompt | llm | StrOutputParser()
        output = await chain.ainvoke({
            "input": inputs["input"],
            "crm_context": str(inputs.get("crm_context", {})),
            "history": inputs.get("history", []),   # ← must be list not string
            "channel": inputs.get("channel", "chat"),
        })
        return {"output": output, "metadata": {"chain": "order_status"}}

    return RunnableLambda(run)

# General Chain
GENERAL_SYSTEM = """You are a warm, helpful customer support agent.

Customer profile:
{crm_context}

Your role:
- Greet the customer by name (use CRM data)
- Understand what they need
- Route them to the right help:
  * "track my order" → tell them to ask about order status
  * "refund/return"  → tell them you can help with that now
  * "technical issue"→ tell them tech support is available
- Keep responses concise and friendly

Channel: {channel}
History: {history}"""

def build_general_chain(llm: HuggingFaceEndpoint):
    prompt = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(GENERAL_SYSTEM),
        HumanMessagePromptTemplate.from_template("{input}"),
    ])

    async def run(inputs: dict) -> dict:
        chain = prompt | llm | StrOutputParser()
        output = await chain.ainvoke({
            "input": inputs["input"],
            "crm_context": str(inputs.get("crm_context", {})),
            "history": inputs.get("history", []),   # ← must be list not string
            "channel": inputs.get("channel", "chat"),
        })
        return {"output": output, "metadata": {"chain": "order_status"}}

    return RunnableLambda(run)