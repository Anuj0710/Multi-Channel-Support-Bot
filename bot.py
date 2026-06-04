"""
   Multi-Channel Customer Support Bot
"""

import asyncio
from typing import Literal
from dotenv import load_dotenv
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint 
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from langchain_classic.memory import ConversationBufferWindowMemory, CombinedMemory
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough


from .crm.client import CRMClient
from .memory.session_store import SessionMemoryStore
from .channels.normalizer import ChannelNormalizer
from .chains.order_chain import build_order_chain
from .chains.refund_chain import build_refund_chain
from .chains.tech_chain import build_tech_chain
from .chains.general_chain import build_general_chain
from .tools.crm_tools import get_crm_tools


load_dotenv()

def get_llm(temperature : float = 0.3):
    return HuggingFaceEndpoint(
        repo_id = "mistralai/Mistral-7B-Instruct-v0.3",
        temperature = temperature,
        max_new_tokens = 512,
    )


# ── Router prompt ─────────────────────────────────────────────────────────────
ROUTER_TEMPLATE = """
You are an intent classifier for a customer support system.
Given the customer message, classify it into exactly one of these intents:

- order_status  : asking about order tracking, delivery, shipping
- refund        : requesting refund, return, cancellation, exchange
- tech_support  : technical issue, product not working, setup help
- general       : greetings, account info, general inquiries

Customer message: {input}
CRM context: {crm_context}

Respond with JSON: {{"destination": "<intent>", "next_inputs": {{"input": "<original message>"}}}}
"""
ROUTER_PROMPT = PromptTemplate(
    input_variables=["input", "crm_context"],
    template=ROUTER_TEMPLATE,
)


#Main Bot
class MultiChannelSupportBOt:

    def __init__(self):
        self.llm = get_llm()
        self.crm = CRMClient()
        self.session_store = SessionMemoryStore()
        self.normalizer = ChannelNormalizer()
        self._chains: dict = {}
        self._build_chains()
    
    def _build_chains(self):
        """Initialise all specialist sub-chains once at startup."""
        crm_tools = get_crm_tools(self.crm)
        self._chains = {
            "order_status": build_order_chain(self.llm, self.crm),
            "refund":       build_refund_chain(self.llm, self.crm, crm_tools),
            "tech_support": build_tech_chain(self.llm),
            "general":      build_general_chain(self.llm),
        }
    
    async def handle_message(
        self,
        raw_message: str,
        channel: Literal["chat", "email", "whatsapp", "ticket"],
        session_id: str,
        customer_id: str | None = None,
    ) -> dict:
        # 1. Normalize
        message = self.normalizer.normalize(raw_message, channel)

        # 2. Session memory (sliding window of last 10 turns)
        memory = self.session_store.get_or_create(session_id)

        # 3. CRM enrichment
        crm_context = {}
        if customer_id:
            crm_context = await self.crm.get_context(customer_id)

        # 4. Classify intent
        intent = await self._classify_intent(message, crm_context)

        # 5. Run specialist chain
        chain = self._chains.get(intent, self._chains["general"])
        response = await chain.ainvoke({
            "input": message,
            "history": memory.load_memory_variables({})["history"],
            "crm_context": crm_context,
            "channel": channel,
        })

        # 6. Persist turn to memory
        memory.save_context({"input": message}, {"output": response["output"]})

        return {
            "session_id": session_id,
            "channel": channel,
            "intent": intent,
            "response": response["output"],
            "crm_used": bool(crm_context),
            "metadata": response.get("metadata", {}),
        }
    async def _classify_intent(self, message: str, crm_context: dict) -> str:
        """Run LLMRouterChain to classify the message intent."""
        router_chain = ROUTER_PROMPT | self.llm | StrOutputParser()
        result = await router_chain.arun(
            input=message,
            crm_context=str(crm_context),
        )
        import json, re
        try:
            cleaned = re.search(r"\{.*\}", result, re.DOTALL).group()
            parsed = json.loads(cleaned)
            return parsed.get("destination", "general")
        except Exception:
            return "general"