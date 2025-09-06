import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
import orjson
from src.main.domain.coin import ChainCoin
from src.main.enums import ChainEnum, CentralizedExchangeEnum, ActionEnum
from src.main.utils.config_reader import build_dependencies
from src.main.redis_client import RedisClient

@pytest_asyncio.fixture
async def manager_config():
    config = await build_dependencies("config.yml")
    yield config
    await config.odos_client.end_client()
    await config.jupiter_client.end_client()
    await config.mexc_client.end_client()
    await config.bitget_client.end_client()
    await config.kucoin_client.end_client()
    await config.dexscreener_client.end_client()
    await config.moralis_client.end_client()


@pytest_asyncio.fixture
async def redis_client(manager_config):
    yield manager_config.redis_client


class TestRedisClient:
    @pytest.mark.asyncio
    async def test_set_coin_list(self, redis_client):
        test_coins = [
            ChainCoin(
                address="0x123",
                chain=ChainEnum.ETHEREUM,
                centralized_exchange=[
                    {
                        "name": "BTC",
                        "cex": CentralizedExchangeEnum.BITGET,
                        "min_confirmation": 1,
                        "withdraw_fee": 0.001,
                        "taker_fee": 0.001
                    }
                ]
            )
        ]

        ttl = 60
        await redis_client.set_coin_list(test_coins, ttl)

        stored_data = await redis_client._client.get('COINS')
        assert stored_data is not None

        notifications = await redis_client._client.xread({"notifier": "0-0"}, count=1)
        assert len(notifications) > 0
        assert notifications[0][1][0][1][b'msg'] == orjson.dumps(ActionEnum.UPDATE_COINS.value)

        await redis_client._client.delete('COINS')
        await redis_client._client.delete('notifier')

    @pytest.mark.asyncio
    async def test_update_prices(self, redis_client):
        test_prices = {
            "BITGET": {
                "BTC/USDT": 50000.0,
                "ETH/USDT": 3000.0
            },
            "MEXC": {
                "BTC/USDT": 50100.0,
                "ETH/USDT": 3010.0
            }
        }

        ttl = 60
        await redis_client.update_prices(test_prices, ttl)

        for exchange in test_prices.keys():
            stored_data = await redis_client._client.get(exchange)
            assert stored_data is not None
            stored_prices = orjson.loads(stored_data)
            assert stored_prices == test_prices[exchange]

        notifications = await redis_client._client.xread({"notifier": "0-0"}, count=1)
        assert len(notifications) > 0
        assert notifications[0][1][0][1][b'msg'] == orjson.dumps(ActionEnum.UPDATE_PRICES.value)

        for exchange in test_prices.keys():
            await redis_client._client.delete(exchange)
        await redis_client._client.delete('notifier')