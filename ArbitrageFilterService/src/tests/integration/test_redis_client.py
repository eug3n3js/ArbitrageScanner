import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
import asyncio
import orjson
from redis.asyncio import Redis
from pydantic import BaseModel

from src.main.clients.redis_client import RedisClient
from src.main.domain import (
    OnchainCoinData, 
    Volume, 
    UserSettings,
    Config
)


@pytest_asyncio.fixture
async def redis_client():
    conf = Config.from_yaml()
    redis = Redis(host=conf.redis.host, port=conf.redis.port)
    client = RedisClient(redis=redis, stream_name="test_stream")
    yield client
    await redis.aclose()


@pytest.mark.asyncio
async def test_wait_for_opportunities(redis_client):
    test_data = [{
        "coin_contract": "0x123",
        "chain": "ethereum",
        "dex": "uniswap",
        "price": 50000.0,
        "cex_list": [{
            "cex": "binance",
            "direction": "buy",
            "name": "BTC",
            "spread": 0.5,
            "price": 50100.0,
            "withdraw_fee": 0.001,
            "deposit_time": 0.5,
        }]
    }]

    async def add_data():
        await asyncio.sleep(0.1)
        await redis_client._client.xadd(
            "test_stream",
            {"data": orjson.dumps(test_data).decode()}
        )
    
    add_task = asyncio.create_task(add_data())
    
    try:
        opportunities = await asyncio.wait_for(
            redis_client.wait_for_opportunities(),
            timeout=2.0
        )
        
        assert len(opportunities) == 1
        opportunity = opportunities[0]
        assert isinstance(opportunity, BaseModel)
        assert hasattr(opportunity, 'coin_contract')
        assert hasattr(opportunity, 'chain')
        assert hasattr(opportunity, 'dex')
        assert hasattr(opportunity, 'price')
        assert hasattr(opportunity, 'cex_list')
        
        assert opportunity.coin_contract == "0x123"
        assert opportunity.chain == "ethereum"
        assert opportunity.dex == "uniswap"
        assert opportunity.price == 50000.0

        assert len(opportunity.cex_list) == 1
        cex = opportunity.cex_list[0]
        assert isinstance(cex, BaseModel)
        assert hasattr(cex, 'cex')
        assert hasattr(cex, 'direction')
        assert hasattr(cex, 'name')
        assert hasattr(cex, 'spread')
        assert hasattr(cex, 'price')
        assert hasattr(cex, 'withdraw_fee')
        assert hasattr(cex, 'deposit_time')
        assert cex.cex == "binance"
        assert cex.direction == "buy"
        assert cex.name == "BTC"
        assert cex.spread == 0.5
        assert cex.price == 50100.0
        assert cex.withdraw_fee == 0.001
        assert cex.deposit_time == 0.5
    
    finally:
        if not add_task.done():
            add_task.cancel()
            try:
                await add_task
            except asyncio.CancelledError:
                pass

@pytest.mark.asyncio
async def test_save_and_get_onchain_stats(redis_client):
    stats = OnchainCoinData(
        liquidity=1000000,
        mcap=5000000,
        volume=100000,
        trade_count=500
    )
    
    await redis_client.save_onchain_stats(
        ca="0x123",
        network="ethereum",
        stats=stats,
        ttl=60
    )
    
    retrieved_stats = await redis_client.get_onchain_stats(
        ca="0x123",
        network="ethereum"
    )
    
    assert retrieved_stats is not None
    assert isinstance(retrieved_stats, BaseModel)
    assert hasattr(retrieved_stats, 'liquidity')
    assert hasattr(retrieved_stats, 'mcap')
    assert hasattr(retrieved_stats, 'volume')
    assert hasattr(retrieved_stats, 'trade_count')
    assert retrieved_stats.liquidity == 1000000
    assert retrieved_stats.mcap == 5000000
    assert retrieved_stats.volume == 100000
    assert retrieved_stats.trade_count == 500

@pytest.mark.asyncio
async def test_save_and_get_cex_volume(redis_client):
    volume = Volume(volume=1000000)
    
    await redis_client.save_cex_volume(
        cex="binance",
        coin="BTC",
        volume=volume,
        ttl=60
    )
    
    retrieved_volume = await redis_client.get_cex_volume(
        cex="binance",
        coin="BTC"
    )
    
    assert retrieved_volume is not None
    assert isinstance(retrieved_volume, BaseModel)
    assert hasattr(retrieved_volume, 'volume')
    assert retrieved_volume.volume == 1000000

@pytest.mark.asyncio
async def test_save_and_get_user_settings(redis_client):
    settings = UserSettings(
        min_cex_volume=100000,
        min_onchain_liquidity=500000,
        min_mcap=1000000,
        min_spread=0.5,
        min_onchain_trades=100,
        min_onchain_volume=50000
    )
    
    await redis_client._client.set(
        "123:setting",
        orjson.dumps(settings.model_dump(mode="json"))
    )
    
    retrieved_settings = await redis_client.get_user_setting(user_id=123)
    
    assert retrieved_settings is not None
    assert isinstance(retrieved_settings, BaseModel)
    assert hasattr(retrieved_settings, 'min_cex_volume')
    assert hasattr(retrieved_settings, 'min_onchain_liquidity')
    assert hasattr(retrieved_settings, 'min_mcap')
    assert hasattr(retrieved_settings, 'min_spread')
    assert hasattr(retrieved_settings, 'min_onchain_trades')
    assert hasattr(retrieved_settings, 'min_onchain_volume')
    assert retrieved_settings.min_cex_volume == 100000
    assert retrieved_settings.min_onchain_liquidity == 500000
    assert retrieved_settings.min_mcap == 1000000
    assert retrieved_settings.min_spread == 0.5
    assert retrieved_settings.min_onchain_trades == 100
    assert retrieved_settings.min_onchain_volume == 50000