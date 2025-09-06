import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))) 

import pytest
import pytest_asyncio
from pydantic import BaseModel
from src.main.enums import CentralizedExchangeEnum
from src.main.utils.config_reader import build_dependencies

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
async def bitget_client(manager_config):
    yield manager_config.bitget_client

@pytest_asyncio.fixture
async def mexc_client(manager_config):
    yield manager_config.mexc_client

@pytest_asyncio.fixture
async def kucoin_client(manager_config):
    yield manager_config.kucoin_client

class TestBitgetClient:
    @pytest.mark.asyncio
    async def test_query_all_currencies_info(self, bitget_client):
        result_dict = {}
        await bitget_client.query_all_currencies_info(result_dict)
        assert isinstance(result_dict, dict)
        assert len(result_dict) > 0
        
        for address, chain_coin in result_dict.items():
            assert isinstance(address, str)
            assert isinstance(chain_coin, BaseModel)
            assert hasattr(chain_coin, 'address')
            assert hasattr(chain_coin, 'chain')
            assert hasattr(chain_coin, 'centralized_exchange')
            assert isinstance(chain_coin.address, str)
            assert isinstance(chain_coin.centralized_exchange, list)
            assert len(chain_coin.centralized_exchange) > 0
            
            for cex_coin in chain_coin.centralized_exchange:
                assert cex_coin.cex.name == CentralizedExchangeEnum.BITGET.name
                assert isinstance(cex_coin, BaseModel)
                assert hasattr(cex_coin, 'name')
                assert hasattr(cex_coin, 'min_confirmation')
                assert hasattr(cex_coin, 'withdraw_fee')
                assert hasattr(cex_coin, 'taker_fee')
                assert isinstance(cex_coin.name, str)
                assert isinstance(cex_coin.min_confirmation, int)
                assert isinstance(cex_coin.withdraw_fee, float)
                assert isinstance(cex_coin.taker_fee, float)
                assert cex_coin.min_confirmation >= 0
                assert cex_coin.withdraw_fee >= 0
                assert cex_coin.taker_fee >= 0

    @pytest.mark.asyncio
    async def test_get_prices(self, bitget_client):
        prices = await bitget_client.get_prices({"BTC", "ETH"})
        assert isinstance(prices, dict)
        assert len(prices) > 0
        for symbol, price in prices.items():
            assert symbol in {"BTC", "ETH"}
            assert isinstance(price, float)
            assert price > 0

    @pytest.mark.asyncio
    async def test_get_recent_volume(self, bitget_client):
        volume = await bitget_client.get_recent_volume("BTC", 10)
        assert isinstance(volume, BaseModel)
        assert hasattr(volume, 'volume')
        assert isinstance(volume.volume, int)
        assert volume.volume >= 0

    @pytest.mark.asyncio
    async def test_get_order_book(self, bitget_client):
        orderbook = await bitget_client.get_order_book("BTC")
        assert isinstance(orderbook, BaseModel)
        assert hasattr(orderbook, 'asks')
        assert hasattr(orderbook, 'bids')
        assert isinstance(orderbook.asks, list)
        assert isinstance(orderbook.bids, list)
        assert len(orderbook.asks) > 0
        assert len(orderbook.bids) > 0
        for ask in orderbook.asks:
            assert len(ask) == 2
            assert isinstance(ask[0], float)  # price
            assert isinstance(ask[1], float)  # amount
            assert ask[0] > 0
            assert ask[1] > 0
        for bid in orderbook.bids:
            assert len(bid) == 2
            assert isinstance(bid[0], float)  # price
            assert isinstance(bid[1], float)  # amount
            assert bid[0] > 0
            assert bid[1] > 0

class TestMexcClient:
    @pytest.mark.asyncio
    async def test_query_all_currencies_info(self, mexc_client):
        result_dict = {}
        await mexc_client.query_all_currencies_info(result_dict)
        assert isinstance(result_dict, dict)
        assert len(result_dict) > 0
        
        for address, chain_coin in result_dict.items():
            assert isinstance(address, str)
            assert isinstance(chain_coin, BaseModel)
            assert hasattr(chain_coin, 'address')
            assert hasattr(chain_coin, 'chain')
            assert hasattr(chain_coin, 'centralized_exchange')
            assert isinstance(chain_coin.address, str)
            assert isinstance(chain_coin.centralized_exchange, list)
            assert len(chain_coin.centralized_exchange) > 0
            
            for cex_coin in chain_coin.centralized_exchange:
                assert cex_coin.cex.name == CentralizedExchangeEnum.MEXC.name
                assert isinstance(cex_coin, BaseModel)
                assert hasattr(cex_coin, 'name')
                assert hasattr(cex_coin, 'min_confirmation')
                assert hasattr(cex_coin, 'withdraw_fee')
                assert hasattr(cex_coin, 'taker_fee')
                assert isinstance(cex_coin.name, str)
                assert isinstance(cex_coin.min_confirmation, int)
                assert isinstance(cex_coin.withdraw_fee, float)
                assert isinstance(cex_coin.taker_fee, float)
                assert cex_coin.min_confirmation >= 0
                assert cex_coin.withdraw_fee >= 0
                assert cex_coin.taker_fee >= 0

    @pytest.mark.asyncio
    async def test_get_prices(self, mexc_client):
        prices = await mexc_client.get_prices({"BTC", "ETH"})
        assert isinstance(prices, dict)
        assert len(prices) > 0
        for symbol, price in prices.items():
            assert symbol in {"BTC", "ETH"}
            assert isinstance(price, float)
            assert price > 0

    @pytest.mark.asyncio
    async def test_get_recent_volume(self, mexc_client):
        volume = await mexc_client.get_recent_volume("BTC", 10)
        assert isinstance(volume, BaseModel)
        assert hasattr(volume, 'volume')
        assert isinstance(volume.volume, int)
        assert volume.volume >= 0

    @pytest.mark.asyncio
    async def test_get_order_book(self, mexc_client):
        orderbook = await mexc_client.get_order_book("BTC")
        assert isinstance(orderbook, BaseModel)
        assert hasattr(orderbook, 'asks')
        assert hasattr(orderbook, 'bids')
        assert isinstance(orderbook.asks, list)
        assert isinstance(orderbook.bids, list)
        assert len(orderbook.asks) > 0
        assert len(orderbook.bids) > 0
        for ask in orderbook.asks:
            assert len(ask) == 2
            assert isinstance(ask[0], float)  # price
            assert isinstance(ask[1], float)  # amount
            assert ask[0] > 0
            assert ask[1] > 0
        for bid in orderbook.bids:
            assert len(bid) == 2
            assert isinstance(bid[0], float)  # price
            assert isinstance(bid[1], float)  # amount
            assert bid[0] > 0
            assert bid[1] > 0

class TestKucoinClient:
    @pytest.mark.asyncio
    async def test_query_all_currencies_info(self, kucoin_client):
        result_dict = {}
        await kucoin_client.query_all_currencies_info(result_dict)
        assert isinstance(result_dict, dict)
        assert len(result_dict) > 0
        
        for address, chain_coin in result_dict.items():
            assert isinstance(address, str)
            assert isinstance(chain_coin, BaseModel)
            assert hasattr(chain_coin, 'address')
            assert hasattr(chain_coin, 'chain')
            assert hasattr(chain_coin, 'centralized_exchange')
            assert isinstance(chain_coin.address, str)
            assert isinstance(chain_coin.centralized_exchange, list)
            assert len(chain_coin.centralized_exchange) > 0
            
            for cex_coin in chain_coin.centralized_exchange:
                assert cex_coin.cex.name == CentralizedExchangeEnum.KUCOIN.name
                assert isinstance(cex_coin, BaseModel)
                assert hasattr(cex_coin, 'name')
                assert hasattr(cex_coin, 'min_confirmation')
                assert hasattr(cex_coin, 'withdraw_fee')
                assert hasattr(cex_coin, 'taker_fee')
                assert isinstance(cex_coin.name, str)
                assert isinstance(cex_coin.min_confirmation, int)
                assert isinstance(cex_coin.withdraw_fee, float)
                assert isinstance(cex_coin.taker_fee, float)
                assert cex_coin.min_confirmation >= 0
                assert cex_coin.withdraw_fee >= 0
                assert cex_coin.taker_fee >= 0

    @pytest.mark.asyncio
    async def test_get_prices(self, kucoin_client):
        prices = await kucoin_client.get_prices({"BTC", "ETH"})
        assert isinstance(prices, dict)
        assert len(prices) > 0
        for symbol, price in prices.items():
            assert symbol in {"BTC", "ETH"}
            assert isinstance(price, float)
            assert price > 0

    @pytest.mark.asyncio
    async def test_get_recent_volume(self, kucoin_client):
        volume = await kucoin_client.get_recent_volume("BTC", 10)
        assert isinstance(volume, BaseModel)
        assert hasattr(volume, 'volume')
        assert isinstance(volume.volume, int)
        assert volume.volume >= 0

    @pytest.mark.asyncio
    async def test_get_order_book(self, kucoin_client):
        orderbook = await kucoin_client.get_order_book("BTC")
        assert isinstance(orderbook, BaseModel)
        assert hasattr(orderbook, 'asks')
        assert hasattr(orderbook, 'bids')
        assert isinstance(orderbook.asks, list)
        assert isinstance(orderbook.bids, list)
        assert len(orderbook.asks) > 0
        assert len(orderbook.bids) > 0
        for ask in orderbook.asks:
            assert len(ask) == 2
            assert isinstance(ask[0], float)  # price
            assert isinstance(ask[1], float)  # amount
            assert ask[0] > 0
            assert ask[1] > 0
        for bid in orderbook.bids:
            assert len(bid) == 2
            assert isinstance(bid[0], float)  # price
            assert isinstance(bid[1], float)  # amount
            assert bid[0] > 0
            assert bid[1] > 0 