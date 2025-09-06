import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from unittest.mock import AsyncMock
from pydantic import BaseModel
from src.main.services.simulation_service import SimulationService
from src.main.dto.cex_swap_simulation import CexSwapSimulationInput, CexSwapSimulationResponse, OrderBook
from src.main.dto.dex_swap_simulation import DexSwapSimulationInput, DexSwapSimulationResponse
from src.main.exceptions import (
    EntityUnprocessableException,
    IncorrectDataException,
    ServiceUnavailableException
)


class TestSimulationService:
    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        SimulationService._instance = None
        yield

    @pytest.fixture
    def collection_client(self):
        return AsyncMock()

    @pytest.fixture
    def redis_client(self):
        return AsyncMock()

    @pytest.fixture
    def simulation_service(self, collection_client, redis_client):
        SimulationService.initialize(
            collection_client=collection_client,
            redis_client=redis_client,
            order_book_ttl=30
        )
        return SimulationService.get_instance()

    @pytest.mark.asyncio
    async def test_simulate_dex_swap_success(self, simulation_service, collection_client):
        swap_data = DexSwapSimulationInput(
            chain="ETHEREUM",
            amount=1.0,
            ca="0x789",
            side="BUY"
        )
        expected_response = DexSwapSimulationResponse(
            out_amount=2.0,
            fee_usdc=0.1
        )
        collection_client.get_swap_simulation.return_value = expected_response
        
        result = await simulation_service.simulate_dex_swap(swap_data)
        
        assert isinstance(result, BaseModel)
        assert hasattr(result, 'out_amount')
        assert hasattr(result, 'fee_usdc')
        assert result.out_amount == 2.0
        assert result.fee_usdc == 0.1
        collection_client.get_swap_simulation.assert_called_once_with(swap_data)

    @pytest.mark.asyncio
    async def test_simulate_dex_swap_error(self, simulation_service, collection_client):
        swap_data = DexSwapSimulationInput(
            chain="ETHEREUM",
            amount=1.0,
            ca="0x789",
            side="BUY"
        )
        collection_client.get_swap_simulation.side_effect = ServiceUnavailableException()
        
        with pytest.raises(ServiceUnavailableException):
            await simulation_service.simulate_dex_swap(swap_data)
        collection_client.get_swap_simulation.assert_called_once_with(swap_data)

    @pytest.mark.asyncio
    async def test_simulate_dex_swap_incorrect_data(self, simulation_service, collection_client):
        swap_data = DexSwapSimulationInput(
            chain="ETHEREUM",
            amount=1.0,
            ca="0x789",
            side="BUY"
        )
        collection_client.get_swap_simulation.side_effect = IncorrectDataException("Invalid data")
        
        with pytest.raises(IncorrectDataException):
            await simulation_service.simulate_dex_swap(swap_data)
        collection_client.get_swap_simulation.assert_called_once_with(swap_data)

    @pytest.mark.asyncio
    async def test_simulate_dex_swap_unprocessable(self, simulation_service, collection_client):
        swap_data = DexSwapSimulationInput(
            chain="ETHEREUM",
            amount=1.0,
            ca="0x789",
            side="BUY"
        )
        collection_client.get_swap_simulation.side_effect = EntityUnprocessableException({"error": "Invalid entity"})
        
        with pytest.raises(EntityUnprocessableException):
            await simulation_service.simulate_dex_swap(swap_data)
        collection_client.get_swap_simulation.assert_called_once_with(swap_data)
    
    @pytest.mark.asyncio
    async def test_simulate_cex_swap_with_cached_orderbook_buy(self, simulation_service, redis_client):
        swap_data = CexSwapSimulationInput(
            cex="BITGET",
            coin="BTC/USDT",
            side="BUY",
            amount=50000.0
        )
        orderbook = OrderBook(
            asks=[[50000.0, 1.0], [50100.0, 2.0]],
            bids=[[49900.0, 1.0], [49800.0, 2.0]]
        )
        redis_client.get_orderbook.return_value = orderbook
        
        result = await simulation_service.simulate_cex_swap(swap_data)
        
        assert isinstance(result, BaseModel)
        assert hasattr(result, 'out_amount')
        assert result.out_amount == 1.0
        redis_client.get_orderbook.assert_called_once_with(
            cex=swap_data.cex,
            coin=swap_data.coin
        )

    @pytest.mark.asyncio
    async def test_simulate_cex_swap_with_cached_orderbook_sell(self, simulation_service, redis_client):
        swap_data = CexSwapSimulationInput(
            cex="BITGET",
            coin="BTC/USDT",
            side="SELL",
            amount=1.0
        )
        orderbook = OrderBook(
            asks=[[50000.0, 1.0], [50100.0, 2.0]],
            bids=[[49900.0, 1.0], [49800.0, 2.0]]
        )
        redis_client.get_orderbook.return_value = orderbook
        
        result = await simulation_service.simulate_cex_swap(swap_data)
        
        assert isinstance(result, BaseModel)
        assert hasattr(result, 'out_amount')
        assert result.out_amount == 49900.0
        redis_client.get_orderbook.assert_called_once_with(
            cex=swap_data.cex,
            coin=swap_data.coin
        )

    @pytest.mark.asyncio
    async def test_simulate_cex_swap_without_cached_orderbook(
        self, 
        simulation_service, 
        redis_client, 
        collection_client
    ):
        swap_data = CexSwapSimulationInput(
            cex="BITGET",
            coin="BTC/USDT",
            side="BUY",
            amount=50000.0
        )
        orderbook = OrderBook(
            asks=[[50000.0, 1.0], [50100.0, 2.0]],
            bids=[[49900.0, 1.0], [49800.0, 2.0]]
        )
        redis_client.get_orderbook.return_value = None
        collection_client.get_cex_order_book.return_value = orderbook
        
        result = await simulation_service.simulate_cex_swap(swap_data)
        
        assert isinstance(result, BaseModel)
        assert hasattr(result, 'out_amount')
        assert result.out_amount == 1.0
        redis_client.get_orderbook.assert_called_once_with(
            cex=swap_data.cex,
            coin=swap_data.coin
        )
        collection_client.get_cex_order_book.assert_called_once_with(
            cex=swap_data.cex,
            coin=swap_data.coin
        )
        redis_client.save_orderbook.assert_called_once_with(
            orderbook=orderbook,
            cex=swap_data.cex,
            coin=swap_data.coin,
            ttl=30
        )

    @pytest.mark.asyncio
    async def test_simulate_cex_swap_empty_orderbook(self, simulation_service, redis_client):
        swap_data = CexSwapSimulationInput(
            cex="BITGET",
            coin="BTC/USDT",
            side="BUY",
            amount=1.0
        )
        orderbook = OrderBook(
            asks=[],
            bids=[]
        )
        redis_client.get_orderbook.return_value = orderbook
        
        result = await simulation_service.simulate_cex_swap(swap_data)
        
        assert isinstance(result, BaseModel)
        assert hasattr(result, 'out_amount')
        assert result.out_amount == 0.0
        redis_client.get_orderbook.assert_called_once_with(
            cex=swap_data.cex,
            coin=swap_data.coin
        )