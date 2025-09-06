from pathlib import Path
import yaml
from pydantic import BaseModel


class AppConfig(BaseModel):
    """Configuration for the application.
    
    This class defines the configuration for the application.
    
    Attributes:
        host (str): The host address of the application
        port (int): The port number of the application
        workers (int): The number of workers for the application
    """
    host: str
    port: int
    workers: int = 1


class RedisConfig(BaseModel):
    """Configuration for the Redis database.
    
    This class defines the configuration for the Redis database.
    
    Attributes:
        host (str): The host address of the Redis database
        port (int): The port number of the Redis database
    """
    host: str
    port: int


class CollectionConfig(BaseModel):
    """Configuration for the collection.
    
    This class defines the configuration for the collection.
    
    Attributes:
        host (str): The host address of the collection
        port (int): The port number of the collection
    """
    host: str
    port: int

class PostgresqlConfig(BaseModel):
    """Configuration for the PostgreSQL database.
    
    This class defines the configuration for the PostgreSQL database.
    
    Attributes:
        host (str): The host address of the PostgreSQL database
        port (int): The port number of the PostgreSQL database
        db: str
        user: str
        password: str
    """
    host: str
    port: int
    db: str
    user: str
    password: str


class JWTConfig(BaseModel):
    """Configuration for the JWT.
    
    This class defines the configuration for the JWT.
    
    Attributes:
        public_key_path (str): The path to the public key
        private_key_path (str): The path to the private key
        algorithm (str): The algorithm to use for the JWT
        expire_refresh (int): The expiration time for the refresh token
        expire_access (int): The expiration time for the access token
    """
    public_key_path: str
    private_key_path: str
    algorithm: str
    expire_refresh: int
    expire_access: int


class Config(BaseModel):
    """Configuration for the application.
    
    This class defines the configuration for the application.
    
    Attributes:
        redis (RedisConfig): The configuration for the Redis database   
        app (AppConfig): The configuration for the application
        collection (CollectionConfig): The configuration for the collection
        jwt (JWTConfig): The configuration for the JWT
        postgres (PostgresqlConfig): The configuration for the PostgreSQL database
    """
    redis: RedisConfig
    app: AppConfig
    collection: CollectionConfig
    jwt: JWTConfig
    postgres: PostgresqlConfig

    @classmethod
    def from_yaml(cls) -> 'Config':
        """Load configuration from YAML file.
        
        This method loads the configuration from a YAML file.
        
        Returns:
            Config: The configuration for the application   
        """
        current_file = Path(__file__).resolve()
        main_dir = current_file.parent.parent.parent.parent
        with open(main_dir / "config.yml", "r") as file:
            config_dict = yaml.safe_load(file)
            return cls(**config_dict)
