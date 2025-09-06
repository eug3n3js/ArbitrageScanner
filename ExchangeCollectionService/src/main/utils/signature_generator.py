import base64
import hashlib
import hmac


class SignatureGenerator:
    """
    Utility class for generating cryptographic signatures for API authentication.
    
    This class provides methods for:
    - Generating HMAC-SHA256 signatures for messages
    - Base64 encoding of messages

    """
    
    def __init__(self, secret_key: str):
        """
        Initialize the signature generator with a secret key.
        
        Args:
            secret_key (str): Secret key used for HMAC signature generation
        """
        self._secret_key = secret_key

    def sign_message(self, message: str) -> str:
        """
        Generate an HMAC-SHA256 signature for the given message.
        
        Args:
            message (str): Message to be signed
            
        Returns:
            str: Hexadecimal representation of the HMAC-SHA256 signature
            
        """
        return hmac.new(
            self._secret_key.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    @staticmethod
    def base_encode(message: str) -> str:
        """
        Encode a message using base64 encoding.
        
        Args:
            message (str): Message to be encoded
            
        Returns:
            str: Base64 encoded string
            
        """
        return base64.b64encode(message.encode('utf-8')).decode('utf-8')



