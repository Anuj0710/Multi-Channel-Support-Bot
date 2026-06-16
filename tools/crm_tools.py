"""
   CRM tools wrappering around crm client
"""

import asyncio
import json
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

class GetOrderInput(BaseModel):
    order_id: str = Field(description="The order ID, e.g. ORD-44821")

class CreateRefundInput(BaseModel):
    order_id: str = Field(description="The order ID to refund")
    reason: str   = Field(description="Short reason for the refund request")

class UpdateTicketInput(BaseModel):
    ticket_id: str = Field(description="Ticket ID, e.g. TKT-9912")
    status: str    = Field(description="New status: open | pending | closed")
    note: str      = Field(default="", description="Optional internal note")

class SendNotificationInput(BaseModel):
    customer_id: str = Field(description="Customer ID from CRM")
    channel: str     = Field(description="Notification channel: email | sms | whatsapp")
    message: str     = Field(description="The message content to send")


def get_crm_tools(crm_client) -> list:

    def get_order_sync(order_id: str) -> str:
        result = asyncio.get_event_loop().run_until_complete(
            crm_client.get_order(order_id)
        )
        return json.dumps(result) if result else f"Order {order_id} not found"
    
    def create_refund_sync(order_id : str, reason : str) -> str:
        result = asyncio.get_event_loop().run_until_complete(
            crm_client.create_refund_request(order_id, reason)
        )
        return json.dumps(result) if result else f"Refund request for {order_id} could not be created"
    
    def update_ticket_sync(ticket_id: str, status: str, note: str = "") -> str:
        result = asyncio.get_event_loop().run_until_complete(
            crm_client.update_ticket(ticket_id, status, note)
        )
        return json.dumps(result)

    def send_notification_sync(customer_id: str, channel: str, message: str) -> str:
        result = asyncio.get_event_loop().run_until_complete(
            crm_client.send_notification(customer_id, channel, message)
        )
        return json.dumps(result)
    
    result = [
        StructuredTool(
            name = "get_order_details",
            description = "Fetch live order details from CRM by order ID. Return status, product, delivery_Date, tracking number",
            func = get_order_sync,
            args_schema = GetOrderInput,
        ),
        StructuredTool(
            name="create_refund_request",
            description="Create a refund/return request in the CRM for a specific order. Call this only after the customer explicitly confirms.",
            func=create_refund_sync,
            args_schema=CreateRefundInput,
        ),
        StructuredTool(
            name="update_ticket_status",
            description="Update the status of a support ticket in the CRM.",
            func=update_ticket_sync,
            args_schema=UpdateTicketInput,
        ),
        StructuredTool(
            name="send_customer_notification",
            description="Send a follow-up notification to the customer via their preferred channel (email, sms, whatsapp).",
            func=send_notification_sync,
            args_schema=SendNotificationInput,
        ),
    ]