from ..domain.arbitrage_opportunity import ArbitrageOpportunities, ArbitrageOpportunity
from ..enums import DirectionEnum, ActionEnum
from ..redis_client import RedisClient

from ..domain.coin import ChainCoin


class SearchEngine:

    """
    Main engine for searching arbitrage opportunities between DEX and CEX exchanges.
    Analyzes price differences and identifies profitable trading opportunities.
    """
    def __init__(self, redis: RedisClient, arbitrage_threshold: float = 0.1):
        """
        Initialize the search engine.
        
        Args:
            redis (RedisClient): Redis client for data storage and retrieval
            arbitrage_threshold (float): Minimum profit threshold for arbitrage opportunities (default: 0.1)
        """
        self._redis = redis
        self._arbitrage_threshold = arbitrage_threshold
        self._coins: list[ChainCoin] = []
        self._prices = None

    def search_arbitrages(self) -> list[ArbitrageOpportunities]:
        """
        Search for arbitrage opportunities between DEX and CEX exchanges.
        
        Returns:
            list[ArbitrageOpportunities]: List of found arbitrage opportunities
            
        Note:
            - Compares prices between DEX and CEX exchanges
            - Calculates potential profit for both DEX->CEX and CEX->DEX directions
            - Only includes opportunities above the arbitrage threshold
        """
        ready_arbitrages: list[ArbitrageOpportunities] = list()
        if not self._prices:
            return ready_arbitrages
        for coin in self._coins:
            arbitrages: list[ArbitrageOpportunity] = list()
            dex_price = self._prices[coin.chain].get(coin.address)
            if not dex_price or dex_price == 0:
                continue
            for cex in coin.centralized_exchange:
                cex_price = self._prices[cex.cex].get(cex.name)
                if not cex_price or cex_price == 0:
                    continue
                dex_cex = (cex_price - dex_price) / dex_price
                cex_dex = (dex_price - cex_price) / cex_price
                deposit_time = cex.min_confirmation*coin.chain.value.average_block_time
                if dex_cex > self._arbitrage_threshold:
                    arbitrages.append(ArbitrageOpportunity(cex=cex.cex,
                                                           direction=DirectionEnum.DEX_CEX,
                                                           name=cex.name,
                                                           spread=dex_cex,
                                                           price=cex_price,
                                                           withdraw_fee=cex.withdraw_fee,
                                                           deposit_time=deposit_time))
                if cex_dex > self._arbitrage_threshold:
                    arbitrages.append(ArbitrageOpportunity(cex=cex.cex,
                                                           direction=DirectionEnum.CEX_DEX,
                                                           name=cex.name,
                                                           spread=cex_dex,
                                                           price=cex_price,
                                                           withdraw_fee=cex.withdraw_fee,
                                                           deposit_time=deposit_time))
            if len(arbitrages) > 0:
                ready_arbitrages.append(ArbitrageOpportunities(coin_contract=coin.address,
                                                               chain=coin.chain,
                                                               dex=coin.chain.value.supported_dex,
                                                               price=dex_price,
                                                               cex_list=arbitrages))
        return ready_arbitrages

    async def run(self):
        """
        Main execution loop of the search engine.
        
        Continuously:
        1. Waits for events from Redis
        2. Updates coin information when UPDATE_COINS event is received
        3. Updates prices when UPDATE_PRICES event is received
        4. Searches for arbitrage opportunities
        5. Pushes found opportunities to Redis
        """
        while True:
            action = await self._redis.wait_for_event()
            if action == ActionEnum.UPDATE_COINS:
                self._coins = await self._redis.get_coins()
            elif action == ActionEnum.UPDATE_PRICES:
                self._prices = await self._redis.get_prices()
                opportunities = self.search_arbitrages()
                await self._redis.push_opportunities(opportunities)
