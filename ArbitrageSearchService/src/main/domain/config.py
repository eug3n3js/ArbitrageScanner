import yaml

from pathlib import Path
from pydantic import BaseModel


class RedisConfig(BaseModel):
    host: str
    port: int


class Config(BaseModel):
    """
    Application configuration.
    
    Attributes:
        redis (RedisConfig): Redis connection settings
        arbitrage_threshold (float): Minimum profit threshold for arbitrage opportunities
    
    Methods:
        from_yaml(): Loads configuration from YAML file
    """
    redis: RedisConfig
    arbitrage_threshold: float

    @classmethod
    def from_yaml(cls) -> 'Config':
        current_file = Path(__file__).resolve()
        main_dir = current_file.parent.parent.parent.parent
        with open(main_dir / "config.yml", "r") as file:
            config_dict = yaml.safe_load(file)
            return cls(**config_dict)
