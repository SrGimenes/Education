"""Consumes events from RabbitMQ and stores notifications in Redis + broadcasts via WebSocket."""
import asyncio
import json

import aio_pika
import redis.asyncio as redis

from app.config import settings

_redis: redis.Redis | None = None
_ws_clients: set = set()  # active WebSocket connections

EXCHANGE_NAME = "mds.events"
QUEUE_NAME = "notifications.all"
BINDING_KEYS = [
    "maintenance.task.reported",
    "maintenance.task.completed",
    "maintenance.task.expired",
    "inventory.stock.updated",
    "inventory.stock.low",
    "tickets.ticket.opened",
    "tickets.ticket.closed",
]

NOTIFICATION_LIST_KEY = "notifications:list"
MAX_NOTIFICATIONS = 200


async def get_redis() -> redis.Redis:
    global _redis
    if not _redis:
        _redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def register_ws(ws):
    _ws_clients.add(ws)


def unregister_ws(ws):
    _ws_clients.discard(ws)


async def _broadcast(message: str):
    dead = set()
    for ws in _ws_clients:
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    _ws_clients -= dead


def _event_to_notification(routing_key: str, data: dict) -> dict:
    templates = {
        "maintenance.task.reported": "🔧 {part} on {machine} marked as done by {reported_by}",
        "maintenance.task.completed": "✅ {part} on {machine} officially completed by {completed_by}",
        "maintenance.task.expired": "🚨 Task expired: {part} on {machine}",
        "inventory.stock.low": "⚠️ Low stock: {part_name} ({part_no}) — {balance} remaining",
        "inventory.stock.updated": "📦 Stock updated: {part_no} — {action} {qty}, balance: {balance}",
        "tickets.ticket.opened": "🎟 New ticket: {machine} on {line} (Priority: {priority})",
        "tickets.ticket.closed": "✅ Ticket #{ticket_id} closed by {closed_by}",
    }
    template = templates.get(routing_key, f"Event: {routing_key}")
    try:
        message = template.format(**data)
    except KeyError:
        message = f"{routing_key}: {json.dumps(data)}"

    return {"type": routing_key, "message": message, "data": data}


async def _on_message(message: aio_pika.abc.AbstractIncomingMessage):
    async with message.process():
        data = json.loads(message.body)
        notification = _event_to_notification(message.routing_key, data)
        notification_json = json.dumps(notification)

        # Store in Redis
        r = await get_redis()
        await r.lpush(NOTIFICATION_LIST_KEY, notification_json)
        await r.ltrim(NOTIFICATION_LIST_KEY, 0, MAX_NOTIFICATIONS - 1)

        # Broadcast to WebSocket clients
        await _broadcast(notification_json)


async def start_consumer():
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)

        for key in BINDING_KEYS:
            await queue.bind(exchange, routing_key=key)

        await queue.consume(_on_message)
    except Exception as e:
        print(f"[notification-service] Consumer error: {e}. Retrying in 5s...")
        await asyncio.sleep(5)
        asyncio.create_task(start_consumer())
