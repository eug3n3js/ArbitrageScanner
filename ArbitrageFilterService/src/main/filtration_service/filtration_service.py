from typing import Optional

from ..clients import RedisClient, CollectionClient
from ..domain import ArbitrageOpportunities, UserSettings, ArbitrageOpportunity


class FiltrationService:
    """
    Service for filtering arbitrage opportunities based on user settings.
    """

    def __init__(self, redis_client: RedisClient, collection_client: CollectionClient):
        """
        Initializes the Filtration service with required clients.
        
        Args:
            redis_client (RedisClient): Redis client for data storage and retrieval
            collection_client (CollectionClient): Collection service client for data fetching
            
        Note:
            Sets default data TTL to 600 seconds (10 minutes)
        """
        self._redis_client = redis_client
        self._collection_client = collection_client
        self._data_ttl = 600

    def set_data_ttl(self, ttl: int):
        """
        Sets the time-to-live for cached data.
        
        Args:
            ttl (int): Time-to-live in seconds
        """
        self._data_ttl = ttl

    async def filter_opportunities(self,
                                   opportunities: list[ArbitrageOpportunities],
                                   user_setting: UserSettings) -> list[dict]:
        """
        Filters arbitrage opportunities based on user settings.
        
        Args:
            opportunities (list[ArbitrageOpportunities]): List of opportunities to filter
            user_setting (UserSettings): User's filtering preferences
            
        Returns:
            list[dict]: Filtered list of opportunities that match user settings
        """
        filtered_opportunities: list[dict] = list()
        for opportunity in opportunities:
            filtered = await self._filter_opportunity(opportunity=opportunity,
                                                      settings=user_setting)
            if filtered:
                filtered_opportunities.append(filtered)
        return filtered_opportunities

    async def _filter_opportunity(self,
                                  opportunity: ArbitrageOpportunities,
                                  settings: UserSettings) -> Optional[dict]:
        cex_arbitrage_list: list[ArbitrageOpportunity] = list()
        onchain_data = await self._redis_client.get_onchain_stats(network=opportunity.chain,
                                                                  ca=opportunity.coin_contract)
        if not onchain_data:
            onchain_data = await self._collection_client.get_onchain_stats(ca=opportunity.coin_contract,
                                                                           chain=opportunity.chain)
            if not onchain_data:
                return None
            await self._redis_client.save_onchain_stats(network=opportunity.chain,
                                                        ca=opportunity.coin_contract,
                                                        stats=onchain_data,
                                                        ttl=self._data_ttl)
        if settings.min_mcap > onchain_data.mcap \
                or settings.min_onchain_liquidity > onchain_data.liquidity \
                or settings.min_onchain_volume > onchain_data.volume \
                or settings.min_onchain_trades > onchain_data.trade_count:
            return None
        for cex in opportunity.cex_list:
            cex_volume = await self._redis_client.get_cex_volume(cex=cex.cex,
                                                                 coin=cex.name)
            if not cex_volume:
                cex_volume = await self._collection_client.get_exchange_volume(cex=cex.cex,
                                                                               coin=cex.name)
                if not cex_volume:
                    continue
            await self._redis_client.save_cex_volume(cex=cex.cex,
                                                     coin=cex.name,
                                                     volume=cex_volume,
                                                     ttl=self._data_ttl)
            if settings.min_cex_volume > cex_volume.volume or settings.min_spread > cex.spread:
                continue
            cex.volume = cex_volume
            cex_arbitrage_list.append(cex)
        if len(cex_arbitrage_list) > 0:
            return ArbitrageOpportunities(coin_contract=opportunity.coin_contract,
                                          chain=opportunity.chain,
                                          dex=opportunity.dex,
                                          price=opportunity.price,
                                          onchain_coin_data=onchain_data,
                                          cex_list=cex_arbitrage_list).model_dump(mode="json")
        return None
