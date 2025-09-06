import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
import orjson
import asyncio
from redis.asyncio import Redis

from src.main.domain.config import Config
from src.main.redis_client.redis_client import RedisClient
from src.main.domain.arbitrage_opportunity import ArbitrageOpportunities
from src.main.enums import ChainEnum, CentralizedExchangeEnum, ActionEnum, DecentralizedExchangeEnum, DirectionEnum

@pytest_asyncio.fixture
async def redis_client():
    conf = Config.from_yaml()
    redis = Redis(host=conf.redis.host, port=conf.redis.port)
    input_stream = 'test_input_stream'
    output_stream = 'test_output_stream'
    block_time = 1000
    client = RedisClient(redis, input_stream, output_stream, block_time)
    yield client
    await redis.aclose()


class TestRedisClient:
    @pytest.mark.asyncio
    async def test_wait_for_event(self, redis_client):
        async def send_message():
            await asyncio.sleep(0.1)
            await redis_client._client.xadd(redis_client._input_stream_name, {'msg': 'UPDATE_PRICES'})

        task = asyncio.create_task(send_message())

        action = await redis_client.wait_for_event()
        assert action == ActionEnum.UPDATE_PRICES
        await task

    @pytest.mark.asyncio
    async def test_get_prices(self, redis_client):
        test_prices = {
            ChainEnum.ETHEREUM.name: {
                "BTC/USDT": 50000.0,
                "ETH/USDT": 3000.0
            },
            CentralizedExchangeEnum.BITGET.name: {
                "BTC/USDT": 50100.0,
                "ETH/USDT": 3010.0
            }
        }

        for key, value in test_prices.items():
            await redis_client._client.set(key, orjson.dumps(value))

        prices = await redis_client.get_prices()

        assert prices[ChainEnum.ETHEREUM] == test_prices[ChainEnum.ETHEREUM.name]
        assert prices[CentralizedExchangeEnum.BITGET] == test_prices[CentralizedExchangeEnum.BITGET.name]

    @pytest.mark.asyncio
    async def test_get_coins(self, redis_client):
        test_coins = [
            {
                "address": "0x123",
                "chain": ChainEnum.ETHEREUM.name,
                "centralized_exchange": [
                    {
                        "name": "BTC",
                        "cex": CentralizedExchangeEnum.BITGET.name,
                        "min_confirmation": 1,
                        "withdraw_fee": 0.001,
                        "taker_fee": 0.001
                    }
                ]
            }
        ]

        await redis_client._client.set("COINS", orjson.dumps(test_coins))

        coins = await redis_client.get_coins()

        assert len(coins) == 1
        assert coins[0].address == test_coins[0]["address"]
        assert coins[0].chain == ChainEnum.ETHEREUM
        assert len(coins[0].centralized_exchange) == 1
        assert coins[0].centralized_exchange[0].name == "BTC"

    @pytest.mark.asyncio
    async def test_push_opportunities(self, redis_client):
        test_opportunities = [
            ArbitrageOpportunities(
                chain=ChainEnum.ETHEREUM,
                coin_contract="0x123",
                dex=DecentralizedExchangeEnum.JUPITER,
                price=50000.0,
                cex_list=[
                    {
                        "name": "BTC",
                        "cex": CentralizedExchangeEnum.BITGET,
                        "min_confirmation": 1,
                        "withdraw_fee": 0.001,
                        "taker_fee": 0.001,
                        "direction": DirectionEnum.CEX_DEX,
                        "spread": 0.001,
                        "price": 50000.0
                    }
                ]
            )
        ]

        await redis_client.push_opportunities(test_opportunities)

        messages = await redis_client._client.xread(
            streams={redis_client._output_stream_name: "0-0"},
            count=1
        )
        assert len(messages) > 0

        message_data = orjson.loads(messages[0][1][0][1][b'data'])
        assert len(message_data) == 1
        assert message_data[0]["chain"] == ChainEnum.ETHEREUM.name
        assert message_data[0]["coin_contract"] == "0x123"
        assert message_data[0]["dex"] == DecentralizedExchangeEnum.JUPITER.name
        assert message_data[0]["price"] == 50000.0
        assert len(message_data[0]["cex_list"]) == 1
        assert message_data[0]["cex_list"][0]["name"] == "BTC"
        assert message_data[0]["cex_list"][0]["cex"] == CentralizedExchangeEnum.BITGET.name
        assert message_data[0]["cex_list"][0]["direction"] == DirectionEnum.CEX_DEX.value
