import inspect
from typing import Optional

from ..common import BaseClient
from ...domain.response_dto import SwapSimulationResponse
from ...enums import ChainEnum
from ...exceptions.exceptions import DataValidationError, ServiceUnavailableError, RateLimitExceededError, \
    ResponseError, ConfigurationError, BadRequestError
from ...utils.helper import dict_type_check


class OdosClient(BaseClient):
    """
    Client for interacting with the Odos decentralized exchange API.
    
    This class provides functionality for:
    - Getting token prices across different chains
    - Simulating token swaps
    - Managing DEX-specific operations
    
    """
    BASE_URL: str = "https://api.odos.xyz"

    def __init__(self,
                 max_retry: int,
                 request_timeout: int):
        """
        Initialize the Odos client.
        
        Args:
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=self.BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)
        self.CHAIN_DICT = {
            ChainEnum.ETHEREUM.name: "1",
            ChainEnum.BSC.name: "56",
            ChainEnum.BASE.name: "8453"
        }

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (ODOS)
        """
        return "ODOS"

    async def get_prices(self,
                         chain: ChainEnum,
                         contract_addresses: list[str]) -> dict:
        """
        Get prices for multiple tokens on a specific chain.
        
        Args:
            chain (ChainEnum): Blockchain network
            contract_addresses (list[str]): List of token contract addresses
            
        Returns:
            dict: Dictionary mapping contract addresses to their prices in USDT
        """
        endpoint = f"/pricing/token/{self.CHAIN_DICT.get(chain.name)}?"
        batch_size = 100
        batch_requests = [f"token_addresses={chain.value.usdt_address}&" + "&".join(
            ["token_addresses=" + contract_address for contract_address in
             contract_addresses[i: min(i + batch_size, len(contract_addresses))]]) for i in
                          range(0, len(contract_addresses), batch_size)]
        data_structure = {
            'tokenPrices': dict
        }
        result_dict: dict[str, float] = dict()
        for batch_request in batch_requests:
            data = await self._inner_request(endpoint=endpoint + batch_request,
                                             method="GET",
                                             headers={"accept": "application/json"})
            if dict_type_check(data, data_structure):
                usdt_price = data["tokenPrices"][chain.value.usdt_address] \
                    if data["tokenPrices"][chain.value.usdt_address] is not None else 1
                for address, price_data in data["tokenPrices"].items():
                    if price_data is not None and address != chain.value.usdt_address:
                        result_dict[address] = price_data / usdt_price
        return result_dict

    async def simulate_swap(self,
                            chain: ChainEnum,
                            amount: float,
                            src_ca: str,
                            dst_ca: str,
                            src_decimals: int,
                            dst_decimals: int) -> SwapSimulationResponse:
        """
        Simulate a token swap on Odos.
        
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
        endpoint = "/sor/quote/v2"
        body: dict = dict()
        body["chainId"] = int(self.CHAIN_DICT.get(chain.name))
        body["inputTokens"] = [
            {
                "amount": str(int(amount * src_decimals)),
                "tokenAddress": src_ca
            }
        ]
        body["outputTokens"] = [
            {
                "proportion": 1,
                "tokenAddress": dst_ca
            }
        ]

        data = await self._outer_request(endpoint=endpoint,
                                         method="POST",
                                         headers={"accept": "application/json", "Content-Type": "application/json"},
                                         json=body)
        data_structure = {
            'outAmounts': list,
            'gasEstimateValue': float
        }
        if not data:
            raise ServiceUnavailableError()
        if not dict_type_check(data, data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        out_amount = data["outAmounts"]
        if len(out_amount) != 1 or not isinstance(out_amount[0], str):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        out_amount = float(int(out_amount[0]) / dst_decimals)
        total_fee_usdc = data["gasEstimateValue"]
        return SwapSimulationResponse(out_amount=out_amount,
                                      fee_usdc=total_fee_usdc)

    async def _outer_request(self, **kwargs) -> Optional[dict]:
        try:
            data = await self._request(**kwargs)
        except (RateLimitExceededError, ConfigurationError) as e:
            self.logger.error(f"{self.get_client_name()}: \n"
                              f"KWARGS: {kwargs} \n"
                              f"Error: {str(e)} \n")
        except ResponseError as e:
            if "Error getting quote" in e.message:
                return {
                    'outAmounts': list(['0']),
                    'gasEstimateValue': float(0)
                }
            self.logger.error(f"{self.get_client_name()}: \n"
                              f"KWARGS: {kwargs} \n"
                              f"Error: {str(e)} \n")
        except BadRequestError as e:
            raise BadRequestError(f"{self.get_client_name()}: {e.message}")
        else:
            return data
        return None
