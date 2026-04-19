import json
import aio_pika

from app.config import settings

_connection: aio_pika.abc.AbstractRobustConnection | None = None
_channel: aio_pika.abc.AbstractChannel | None = None

EXCHANGE_NAME = "mds.events"


async def connect():
    global _connection, _channel
    _connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    _channel = await _connection.channel()
    await _channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)


async def publish(routing_key: str, data: dict):
    if not _channel:
        await connect()
    exchange = await _channel.get_exchange(EXCHANGE_NAME)
    await exchange.publish(
        aio_pika.Message(body=json.dumps(data).encode(), content_type="application/json"),
        routing_key=routing_key,
    )


async def disconnect():
    global _connection, _channel
    if _connection:
        await _connection.close()
    _connection = None
    _channel = None
