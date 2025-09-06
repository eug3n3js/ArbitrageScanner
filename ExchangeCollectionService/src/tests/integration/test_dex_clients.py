import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
from pydantic import BaseModel
from src.main.enums import ChainEnum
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
async def odos_client(manager_config):
    yield manager_config.odos_client


@pytest_asyncio.fixture
async def jupiter_client(manager_config):
    yield manager_config.jupiter_client


class TestOdosClient:
    @pytest.mark.asyncio
    async def test_get_prices_ethereum(self, odos_client):
        prices = await odos_client.get_prices(
            chain=ChainEnum.ETHEREUM,
            contract_addresses=[
                "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT
                "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"   # USDC
            ]
        )
        assert isinstance(prices, dict)
        assert len(prices) > 0
        for address, price in prices.items():
            assert isinstance(address, str)
            assert isinstance(price, float)
            assert price > 0

    @pytest.mark.asyncio
    async def test_simulate_swap_ethereum(self, odos_client):
        # Тестируем симуляцию свопа USDT -> USDC на Ethereum
        swap = await odos_client.simulate_swap(
            chain=ChainEnum.ETHEREUM,
            amount=1000.0,  # 1000 USDT
            src_ca="0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT
            dst_ca="0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
            src_decimals=6,
            dst_decimals=6
        )
        assert isinstance(swap, BaseModel)  
        assert hasattr(swap, 'out_amount') 
        assert hasattr(swap, 'fee_usdc')
        assert swap.out_amount > 0
        assert swap.fee_usdc > 0


class TestJupiterClient:
    @pytest.mark.asyncio
    async def test_get_prices(self, jupiter_client):
        # Тестируем получение цен для токенов на Solana
        prices = await jupiter_client.get_prices(
            chain=ChainEnum.SOLANA,
            contract_addresses=[
                "So11111111111111111111111111111111111111112",  # SOL
                "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC
            ],
        )
        assert isinstance(prices, dict)
        assert len(prices) > 0
        for address, price in prices.items():
            assert isinstance(address, str)
            assert isinstance(price, float)
            assert price > 0

    @pytest.mark.asyncio
    async def test_simulate_swap(self, jupiter_client):

        response = await jupiter_client.simulate_swap(
            chain=ChainEnum.SOLANA,
            amount=1,  # 1 SOL
            src_ca="So11111111111111111111111111111111111111112",  # SOL
            dst_ca="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
            src_decimals=9,  # SOL имеет 9 десятичных знаков
            dst_decimals=6   # USDC имеет 6 десятичных знаков
        )
        print(response)
        assert isinstance(response, BaseModel)
        assert hasattr(response, 'out_amount')
        assert hasattr(response, 'fee_usdc')
        assert response.out_amount >= 0
        assert response.fee_usdc >= 0
