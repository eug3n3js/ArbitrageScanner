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
async def moralis_client(manager_config):
    yield manager_config.moralis_client


@pytest_asyncio.fixture
async def dexscreener_client(manager_config):
    yield manager_config.dexscreener_client


class TestMoralisClient:
    @pytest.mark.asyncio
    async def test_get_decimals_erc20(self, moralis_client):
        # Тестируем получение decimals для USDT на Ethereum
        decimals = await moralis_client.get_decimals(
            contract_address="0xdAC17F958D2ee523a2206206994597C13D831ec7",
            chain=ChainEnum.ETHEREUM
        )
        assert isinstance(decimals, int)
        assert decimals == 6

    @pytest.mark.asyncio
    async def test_get_decimals_solana(self, moralis_client):
        decimals = await moralis_client.get_decimals(
            contract_address="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
            chain=ChainEnum.SOLANA
        )
        assert isinstance(decimals, int)
        assert decimals == 6  # USDC имеет 6 decimals


class TestDexScreenerClient:
    @pytest.mark.asyncio
    async def test_get_onchain_stats_solana(self, dexscreener_client):
        # Тестируем получение статистики для USDC на Solana
        stats = await dexscreener_client.get_onchain_stats(
            contract_address="So11111111111111111111111111111111111111112",
            chain=ChainEnum.SOLANA
        )
        assert isinstance(stats, BaseModel)
        assert hasattr(stats, 'liquidity')
        assert hasattr(stats, 'mcap')
        assert hasattr(stats, 'trade_count')
        assert hasattr(stats, 'volume')
        assert isinstance(stats.liquidity, int)
        assert isinstance(stats.mcap, int)
        assert isinstance(stats.trade_count, int)
        assert isinstance(stats.volume, int)
        assert stats.liquidity >= 0
        assert stats.mcap >= 0
        assert stats.trade_count >= 0
        assert stats.volume >= 0

