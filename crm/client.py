"""Database for the cutomer

In production : Swap methods for real saleforce / SDK calls
"""

import asyncio
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Order:
    order_id : str
    product: str
    status: str
    amount: float
    currency: str = "INR"
    estimate_delivery: Optional[str] = None
    tracking_number: Optional[str] = None

@dataclass
class Ticket:
    ticket_id: str
    subject: str
    status: str
    priority: str

@dataclass
class Customer:
    customer_id : str
    name : str
    email: str
    tier : str  # Standard / gold / platinum
    orders : list[Order] = field(default_factory=list)
    open_ticket: list[Ticket] = field(default_factory=list)
    lifetime_value : float = 0.0

#DataBase

_MOCK_DB: dict[str, Customer] = {
    "CUST-001": Customer(
        customer_id="CUST-001",
        name="Priya Sharma",
        email="priya@example.com",
        tier="gold",
        lifetime_value=245000.0,
        orders=[
            Order("ORD-44821", "MacBook Air M3", "shipped",   119999, estimate_delivery="Jun 3", tracking_number="IND9928811"),
            Order("ORD-44603", "AirPods Pro",    "processing", 24999),
        ],
        open_ticket=[
            Ticket("TKT-9912", "MacBook setup issue", "open",   "high"),
            Ticket("TKT-9801", "Refund request",      "closed", "medium"),
        ],
    ),
    "CUST-002": Customer(
        customer_id="CUST-002",
        name="Rahul Mehta",
        email="rahul@example.com",
        tier="standard",
        lifetime_value=12000.0,
        orders=[
            Order("ORD-44210", "iPad Air", "delivered", 59999, estimate_delivery="May 28"),
        ],
        open_ticket=[],
    ),
}


class CRMClient:

    async def get_context(self, customer_id: str)-> dict:

        await asyncio.sleep(0.05)
        customer = _MOCK_DB.get(customer_id)
        if not customer:
            return {"Found" : False, "Customer_id": customer_id}
        return {
            "Found" : True,
            "Customer_id": customer.customer_id,
            "Name": customer.name,
            "Email": customer.email,
            "Tier": customer.tier,
            "Lifetime_Value": customer.lifetime_value,
            "Orders" : [self._serialize_order(o) for o in customer.orders],
            "open_ticket" : [self._serialize_ticket(t) for t in customer.open_ticket],
        }
    
    async def get_order(self, order_id : str) -> dict | None:
        await asyncio.sleep(0.03)
        for customer in _MOCK_DB.values():
            for order in customer.orders:
                if order.order_id == order_id:
                    return self._serialize_order(order)
        return None
    
    async def create_refund_request(self, order_id: str, reason: str) -> dict:
        
        await asyncio.sleep(0.05)
        ticket_id = f"TKT -{hash(order_id + reason) % 90000 + 10000}"
        return{
            "Success": True,
            "ticket_id": ticket_id,
            "message": f"Refund Request {ticket_id} created for {order_id}.",
            "estimated_days": 3,
        }
    
    async def send_notification(
            self,
            customer_id: str,
            channel: str,
            message: str,
    ) -> dict:
        """ Send Notification"""
        await asyncio.sleep(0.02)
        print(f"[CRM Notify] {channel.upper()} -> {customer_id}: {message[:60]}..")
# Serializers

    @staticmethod
    def _serialize_order(o: Order) -> dict:
        return{
            "order_id": o.order_id,
            "product": o.product,
            "status": o.status,
            "amount": o.amount,
            "currency": o.currency,
            "estimated_delivery": o.estimate_delivery,
            "tracking_number": o.tracking_number,
        }

    @staticmethod
    def _serialize_ticket(t: Ticket) -> dict:
        return{
            "ticket_id": t.ticket_id,
            "subject": t.subject,
            "status": t.status,
            "priority": t.priority,
        }