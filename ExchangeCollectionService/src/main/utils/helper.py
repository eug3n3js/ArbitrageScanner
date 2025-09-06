from typing import Optional

from eth_utils import is_checksum_address
from base58 import b58decode

from ..exceptions.exceptions import IncorrectInputError
from ..enums import CentralizedExchangeEnum, ChainEnum, SideEnum


def dict_type_check(input_dict: dict, types: dict[str, type]) -> bool:
    """
    Check if a dictionary contains fields of specified types.
    
    Args:
        input_dict (dict): Dictionary to check
        types (dict[str, type]): Dictionary mapping field names to their expected types
        
    Returns:
        bool: True if all fields exist and have correct types, False otherwise
    """
    if not isinstance(input_dict, dict):
        return False
    for field, field_type in types.items():
        if input_dict.get(field) is None or not isinstance(input_dict.get(field), field_type):
            return False
    return True


def convert_to_bool(input_string: str) -> Optional[bool]:
    """
    Convert a string representation of a boolean to a boolean value.
    
    Args:
        input_string (str): String to convert
        
    Returns:
        Optional[bool]: Boolean value if conversion is successful, None otherwise
    """
    if input_string == "true":
        return True
    if input_string == "True":
        return True
    if input_string == "false":
        return False
    if input_string == "False":
        return False
    return None


def validate_ca(ca: str) -> str:
    """
    Validate a contract address format.
    
    Args:
        ca (str): Contract address to validate
        
    Returns:
        str: Validated contract address
        
    Raises:
        IncorrectInputError: If the contract address format is invalid
    """
    if len(ca) < 3:
        raise IncorrectInputError(f'Incorrect contract address : {ca}')
    if ca[:2] == '0x':
        if len(ca) != 42 or not is_checksum_address(ca):
            raise IncorrectInputError(f'Incorrect erc-20 contract address : {ca}')
    else:
        if len(b58decode(ca)) != 32:
            raise IncorrectInputError(f'Incorrect sol contract address : {ca}')
    return ca


def validate_chain_name(chain: str) -> str:
    """
    Validate a blockchain network name.
    
    Args:
        chain (str): Chain name to validate
        
    Returns:
        str: Validated chain name
        
    Raises:
        IncorrectInputError: If the chain name is not supported
    """
    try:
        ChainEnum[chain]
    except KeyError:
        raise IncorrectInputError(f'Incorrect name of chain : {chain}')
    return chain


def validate_side_name(side: str) -> str:
    """
    Validate a trade side name.
    
    Args:
        side (str): Side name to validate
        
    Returns:
        str: Validated side name
        
    Raises:
        IncorrectInputError: If the side name is not supported
    """
    try:
        SideEnum[side]
    except KeyError:
        raise IncorrectInputError(f'Incorrect name of chain : {side}')
    return side


def validate_cex_name(cex: str) -> str:
    """
    Validate a centralized exchange name.
    
    Args:
        cex (str): Exchange name to validate
        
    Returns:
        str: Validated exchange name
        
    Raises:
        IncorrectInputError: If the exchange name is not supported
    """
    try:
        CentralizedExchangeEnum[cex]
    except KeyError:
        raise IncorrectInputError(f'Incorrect name of centralized exchange : {cex}')
    return cex
