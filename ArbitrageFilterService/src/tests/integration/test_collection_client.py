import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
from pydantic import BaseModel

from src.main.domain import Config
from src.main.clients.collection_client import CollectionClient


@pytest_asyncio.fixture
async def collection_client():
    conf = Config.from_yaml()
    client = CollectionClient(base_url=f"http://{conf.collection.host}:{conf.collection.port}")
    yield client
    await client._session.close()


@pytest.mark.asyncio
async def test_get_onchain_stats(collection_client):
    stats = await collection_client.get_onchain_stats(
        ca="0xdAC17F958D2ee523a2206206994597C13D831ec7",
        chain="ETHEREUM"
    )
    
    assert isinstance(stats, BaseModel)
    assert hasattr(stats, 'liquidity')
    assert hasattr(stats, 'mcap')
    assert hasattr(stats, 'volume')
    assert hasattr(stats, 'trade_count')
    
    assert stats.liquidity > 0
    assert stats.mcap > 0
    assert stats.volume > 0
    assert stats.trade_count > 0

@pytest.mark.asyncio
async def test_get_exchange_volume(collection_client):
    volume = await collection_client.get_exchange_volume(
        coin="BTC",
        cex="MEXC"
    )
    
    if volume is not None:
        assert isinstance(volume, BaseModel)
        assert hasattr(volume, 'volume')
        
        assert volume.volume > 0
