import bcrypt


def hash_password(password: str) -> bytes:
    """Hashes password using bcrypt.
    
    Args:
        password (str): Plain text password
        
    Returns:
        str: Hashed password
    """
    salt = bcrypt.gensalt()
    bytes_pwd = password.encode()
    return bcrypt.hashpw(password=bytes_pwd,
                         salt=salt)


def check_password(password: str, hashed_password: bytes) -> bool:
    """Verifies password against hash.
    
    Args:
        plain_password (str): Plain text password
        hashed_password (str): Hashed password
        
    Returns:
        bool: True if password matches, False otherwise
    """
    return bcrypt.checkpw(password=password.encode(),
                          hashed_password=hashed_password)
