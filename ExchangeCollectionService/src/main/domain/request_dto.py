from pydantic import BaseModel, confloat, field_validator, constr

from ..utils.helper import validate_ca, validate_cex_name, validate_chain_name, validate_side_name


class SwapSimulationInput(BaseModel):
    """
    Input model for token swap simulation requests.
    
    Attributes:
        chain (str): Blockchain network name
        ca (str): Contract address of the token
        side (str): Side of the swap operation (buy/sell)
        amount (float): Amount to swap (must be greater than 0)
    """
    chain: str
    ca: str
    side: str
    amount: confloat(gt=0)

    @field_validator("ca")
    @classmethod
    def validate_contract_address(cls, value: str) -> str:
        return validate_ca(value)

    @field_validator("chain")
    @classmethod
    def validate_chain(cls, value: str):
        return validate_chain_name(value)

    @field_validator("side")
    @classmethod
    def validate_side(cls, value: str):
        return validate_side_name(value)


class CexDataInput(BaseModel):
    """
    Input model for centralized exchange data requests.
    
    Attributes:
        cex (str): Name of the centralized exchange
        coin (str): Trading pair or coin symbol
    """
    cex: str
    coin: constr(min_length=1)

    @field_validator("cex")
    @classmethod
    def validate_cex(cls, value: str) -> str:
        return validate_cex_name(value)


class OnchainDataInput(BaseModel):
    """
    Input model for on-chain data requests.
    
    Attributes:
        chain (str): Blockchain network name
        ca (str): Contract address of the token
    """
    chain: str
    ca: str

    @field_validator("ca")
    @classmethod
    def validate_contract_address(cls, value: str) -> str:
        return validate_ca(value)

    @field_validator("chain")
    @classmethod
    def validate_chain(cls, value: str):
        return validate_chain_name(value)
