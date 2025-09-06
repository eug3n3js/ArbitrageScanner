import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
from redis.asyncio import Redis
from src.main.domain import Config
from src.main.clients.redis import RedisClient
from src.main.dto.cex_swap_simulation import OrderBook
from src.main.dto.setting import SettingBase

class TestRedisClient:

    @pytest_asyncio.fixture
    async def redis_client(self):
        conf = Config.from_yaml()
        redis = Redis(host=conf.redis.host, port=conf.redis.port)
        yield RedisClient(redis)
        await redis.aclose()

    @pytest.mark.asyncio
    async def test_save_and_get_refresh_token(self, redis_client):
        user_id = 1
        token_id = "test-token-123"
        await redis_client.save_refresh(user_id, token_id)
        result = await redis_client.get_refresh_by_id(user_id)
        

        assert result == token_id
        ttl = await redis_client.redis.ttl(f"{user_id}:refresh")
        assert ttl > 0
        assert ttl <= redis_client.ttl * 60 * 60

    @pytest.mark.asyncio
    async def test_delete_refresh_token(self, redis_client):
        user_id = 1
        token_id = "test-token-123"
        await redis_client.save_refresh(user_id, token_id)
        
        await redis_client.delete_refresh(user_id)
        result = await redis_client.get_refresh_by_id(user_id)
        
        assert result is None

    @pytest.mark.asyncio
    async def test_save_and_get_setting(self, redis_client):
        user_id = 1
        setting = SettingBase(
            id=1,
            name="Test Setting",
            is_main=True,
            user_id=user_id,
            min_cex_volume=1000,
            min_onchain_volume=1000,
            min_onchain_liquidity=100000,
            min_onchain_trades=10,
            min_mcap=1000000,
            min_spread=0.0001
        )
        ttl = 900

        await redis_client.save_setting(setting, user_id, ttl)
        raw_setting = await redis_client.redis.get(f"{user_id}:setting")
        result = await redis_client.redis.ttl(f"{user_id}:setting")
        
        assert raw_setting is not None
        assert result == ttl

    @pytest.mark.asyncio
    async def test_save_and_get_orderbook(self, redis_client):
        cex = "binance"
        coin = "BTC/USDT"
        orderbook = OrderBook(
            bids=[[1000.0, 1.0], [999.0, 2.0]],
            asks=[[1001.0, 1.0], [1002.0, 2.0]]
        )
        ttl = 60
        
        await redis_client.save_orderbook(orderbook, cex, coin, ttl)
        result = await redis_client.get_orderbook(cex, coin)
        
        assert result is not None
        assert isinstance(result, OrderBook)
        assert result.bids == orderbook.bids
        assert result.asks == orderbook.asks
        ttl_result = await redis_client.redis.ttl(f"{cex}:{coin}:orderbook")
        assert ttl_result == ttl
