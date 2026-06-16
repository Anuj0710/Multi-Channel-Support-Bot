"""
   FASTAPI server
"""

import asyncio
import json
from pydantic import BaseModel
from typing import Literal, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException

from bot import MultiChannelSupportBOt

app = FastAPI(title = "Multi-Channel Support Bot", version = "1.0.0")
bot = MultiChannelSupportBOt()

class MessageRequest(BaseModel):
    message: str
    channel: Literal["chat", "email", "whatsapp", "ticket"]
    session_id: str
    customer_id: Optional[str] = None

class MessageResponse(BaseModel):
    session_id: str
    channel : str
    intent : str
    response: str
    crm_used : bool

@app.post("/message", response_model = MessageResponse)
async def handle_message(req:MessageRequest):
    try:
        result = await bot.handle_message(
            raw_message= req.message,
            channel=req.channel,
            session_id = req.session_id,
            customer_id = req.customer_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail = str(e))

@app.websocket("/ws/{session_id}")
async def websocket_handler(websocket : WebSocket, session_id : str):
    await websocket.accept()
    print(f"[WS] Session Connected : {session_id}")

    try:
        raw = await websocket.receive_text()
        payload = json.loads(raw)

        result = await bot.handle_message(
            raw_message=payload["message"],
            channel=payload.get("channel", "chat"),
            session_id=session_id,
            customer_id=payload.get("customer_id"),
        )

        await websocket.send_text(json.dumps({
                "type": "response",
                "intent": result["intent"],
                "response": result["response"],
                "crm_used": result["crm_used"],
            }))
    
    except WebSocketDisconnect:
        print(f"[WS] Session disconnected: {session_id}")

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_sessions": bot.session_store.session_count(),
    }

class WebhookPayload(BaseModel):
    From: str
    Body: str
    ProfileName: Optional[str] = None   # WhatsApp
    To: Optional[str] = None

@app.post("/webhook/whatsapp")
async def whatsapp_webhook(payload: WebhookPayload):
    """
    Twilio sends a POST here when a WhatsApp message arrives.
    We respond synchronously (Twilio expects TwiML or 200 OK).
    """
    session_id = f"wa_{payload.From.replace('+','').replace(':','_')}"
    result = await bot.handle_message(
        raw_message=payload.Body,
        channel="whatsapp",
        session_id=session_id,
        customer_id=None,   # lookup by phone in production
    )
    # Return TwiML response
    return {
        "twiml": f"<Response><Message>{result['response']}</Message></Response>"
    }

@app.post("/webhook/email")
async def email_webhook(payload: dict):
    """
    SendGrid Inbound Parse webhook.
    """
    raw_email = payload.get("text", payload.get("html", ""))
    sender = payload.get("from", "unknown")
    session_id = f"email_{hash(sender) % 999999}"

    result = await bot.handle_message(
        raw_message=raw_email,
        channel="email",
        session_id=session_id,
        customer_id=None,
    )
    # In production: call SendGrid API to send the reply
    print(f"[EMAIL REPLY] To: {sender}\n{result['response']}")
    return {"status": "processed"}