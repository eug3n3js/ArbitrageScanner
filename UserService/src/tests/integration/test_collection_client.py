import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
from src.main.domain import Config
from src.main.clients.collection_client import CollectionClient
from src.main.dto.cex_swap_simulation import OrderBook
from src.main.dto.dex_swap_simulation import DexSwapSimulationInput, DexSwapSimulationResponse


class TestCollectionClient:
    @pytest_asyncio.fixture
    async def collection_client(self):
        conf = Config.from_yaml()
        client = CollectionClient(base_url=f"http://{conf.collection.host}:{conf.collection.port}")
        yield client
        await client._session.close()

    @pytest.mark.asyncio
    async def test_get_cex_order_book_success(self, collection_client):
        coin = "BTC"
        cex = "MEXC"
    
        result = await collection_client.get_cex_order_book(coin, cex)
    
        assert isinstance(result, OrderBook)
        assert len(result.bids) > 0
        assert len(result.asks) > 0
        for bid in result.bids:
            assert len(bid) == 2
            assert isinstance(bid[0], float)
            assert isinstance(bid[1], float)
            assert bid[0] >= 0
            assert bid[1] >= 0
        for ask in result.asks:
            assert len(ask) == 2
            assert isinstance(ask[0], float)
            assert isinstance(ask[1], float)
            assert ask[0] >= 0
            assert ask[1] >= 0
    
    @pytest.mark.asyncio
    async def test_get_swap_simulation_success(self, collection_client):
        input_data = DexSwapSimulationInput(
            chain="ETHEREUM",
            ca="0x6982508145454Ce325dDbE47a25d4ec3d2311933",
            side="SELL",
            amount=1000
        )
    
        result = await collection_client.get_swap_simulation(input_data)
    
        assert isinstance(result, DexSwapSimulationResponse)
        assert hasattr(result, 'out_amount')
        assert hasattr(result, 'fee_usdc')
        assert result.out_amount >= 0
        assert result.fee_usdc >= 0





