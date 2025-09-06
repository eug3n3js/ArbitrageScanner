import inspect
from time import time
from typing import Optional

from ..common import BaseClient
from ...domain.response_dto import SwapSimulationResponse
from ...enums import ChainEnum
from ...exceptions.exceptions import ServiceUnavailableError, DataValidationError, BadRequestError
from ...utils.helper import dict_type_check


class JupiterClient(BaseClient):
    """
    Client for interacting with the Jupiter decentralized exchange API.
    
    This class provides functionality for:
    - Getting token prices
    - Simulating token swaps
    - Managing SOL price updates
    - Handling DEX-specific operations

    """
    BASE_URL: str = "https://api.jup.ag"

    def __init__(self,
                 max_retry: int = 2,
                 request_timeout: int = 1,
                 sol_price_update_timeout: int = 300):
        """
        Initialize the Jupiter client.
        
        Args:
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
            sol_price_update_timeout (int): Timeout for SOL price updates in seconds
        """
        super().__init__(base_url=self.BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)
        self.sol_price_update_timeout = sol_price_update_timeout
        self._sol_price = None
        self._sol_price_last_update = None

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (JUPITER)
        """
        return "JUPITER"

    @property
    async def _get_sol_price(self) -> Optional[float]:
        """
        Get the current SOL price with caching.
        
        Returns:
            Optional[float]: Current SOL price in USDC, or None if unavailable
        """
        if self._sol_price_last_update is None or time() - self._sol_price_last_update > self.sol_price_update_timeout:
            data = await self.get_prices(ChainEnum.SOLANA, ["So11111111111111111111111111111111111111112"],
                                         "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v")
            if not data.get("So11111111111111111111111111111111111111112"):
                self._sol_price = None
            else:
                self._sol_price = data["So11111111111111111111111111111111111111112"]
                self._sol_price_last_update = time()
        return self._sol_price

    async def get_prices(self,
                         chain: ChainEnum,
                         contract_addresses: list[str],
                         vs_token: str = None) -> dict:
        """
        Get prices for multiple tokens.
        
        Args:
            chain (ChainEnum): Blockchain network
            contract_addresses (list[str]): List of token contract addresses
            vs_token (str, optional): Token to get prices in terms of
            
        Returns:
            dict: Dictionary mapping contract addresses to their prices
        """
        if not vs_token:
            vs_token = chain.value.usdt_address
        endpoint = "/price/v2?ids="
        batch_size = 100
        batch_requests = [",".join(
            [contract_address for contract_address in
             contract_addresses[i: min(i + batch_size, len(contract_addresses))]]) + f"&vsToken={vs_token}" for i in
                          range(0, len(contract_addresses), batch_size)]
        data_structure = {
            'data': dict
        }
        price_data_structure = {
            'price': str
        }
        result_dict: dict[str, float] = dict()
        for batch_request in batch_requests:
            data = await self._inner_request(endpoint=endpoint + batch_request,
                                             method="GET",
                                             headers={"accept": "application/json"})
            if dict_type_check(data, data_structure):
                for address, price_data in data["data"].items():
                    if dict_type_check(price_data, price_data_structure) \
                            and address != ChainEnum.SOLANA.value.usdt_address:
                        result_dict[address] = float(price_data["price"])
        return result_dict

    async def simulate_swap(self,
                            chain: ChainEnum,
                            amount: float,
                            src_ca: str,
                            dst_ca: str,
                            src_decimals: int,
                            dst_decimals: int) -> SwapSimulationResponse:
        """
        Simulate a token swap on Jupiter.
        
        Args:
            chain (ChainEnum): Blockchain network
            amount (float): Amount of source token to swap
            src_ca (str): Source token contract address
            dst_ca (str): Destination token contract address
            src_decimals (int): Number of decimals for source token
            dst_decimals (int): Number of decimals for destination token
            
        Returns:
            SwapSimulationResponse: Simulation results including output amount and fees
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        quote_endpoint = "/swap/v1/quote"
        params = dict()
        params['inputMint'] = src_ca
        params['outputMint'] = dst_ca
        params['amount'] = int(amount*src_decimals)
        params['slippageBps'] = 50
        params['restrictIntermediateTokens'] = 'true'
        quote_data = await self._outer_request(endpoint=quote_endpoint,
                                               method="GET",
                                               params=params)
        if not quote_data:
            raise ServiceUnavailableError()
        quote_data_structure = {
            'outAmount': str
        }
        if not dict_type_check(quote_data, quote_data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(quote_data) + "\n")
            raise DataValidationError()
        if int(quote_data['outAmount']) == 0:
            return SwapSimulationResponse(out_amount=0,
                                          fee_usdc=0)
        build_endpoint = "/swap/v1/swap"
        body = dict()
        body["quoteResponse"] = quote_data
        body["userPublicKey"] = "3Dco8GZztd55fqPt5DVYg7YnD6E9vv3w6eC8BYqbQDxR"
        body["dynamicComputeUnitLimit"] = True
        swap_data = await self._inner_request(endpoint=build_endpoint,
                                              method="POST",
                                              headers={"Content-Type": "application/json"},
                                              json=body)
        swap_data_structure = {
            'prioritizationFeeLamports': int,
            'prioritizationType': dict
        }
        p_type_structure = {
            'computeBudget': dict
        }
        c_budget_structure = {
            'estimatedMicroLamports': int
        }
        if not swap_data:
            raise ServiceUnavailableError()
        if not dict_type_check(swap_data, swap_data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(swap_data) + "\n")
            raise DataValidationError()
        p_type = swap_data['prioritizationType']
        if not dict_type_check(p_type, p_type_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(p_type) + "\n")
            raise DataValidationError()
        c_budget = p_type['computeBudget']
        if not dict_type_check(c_budget, c_budget_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(c_budget) + "\n")
            raise DataValidationError()
        out_amount = float(quote_data['outAmount']) / dst_decimals
        if not await self._get_sol_price:
            raise ServiceUnavailableError()
        fee_lamports = swap_data['prioritizationFeeLamports'] + c_budget['estimatedMicroLamports']
        total_fee_usdc = float(fee_lamports / 10 ** 9) * await self._get_sol_price
        return SwapSimulationResponse(out_amount=out_amount,
                                      fee_usdc=total_fee_usdc)

    async def _outer_request(self, **kwargs) -> Optional[dict]:
        try:
            data = await super()._outer_request(**kwargs)
        except BadRequestError as e:
            if "TOKEN_NOT_TRADABLE" in e.message:
                return {'outAmount': '0'}
            raise BadRequestError(e.message)
        else:
            return data
