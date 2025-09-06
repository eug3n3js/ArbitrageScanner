from pathlib import Path
import yaml
from pydantic import BaseModel


class AppConfig(BaseModel):
    host: str
    port: int
    workers: int = 1


class RedisConfig(BaseModel):
    host: str
    port: int


class CollectionConfig(BaseModel):
    host: str
    port: int


class JWTConfig(BaseModel):
    public_key_path: str
    algorithm: str


class Config(BaseModel):
    """
    Main configuration model that combines all service configurations.
    
    Attributes:
        redis (RedisConfig): Redis configuration
        app (AppConfig): Application configuration
        collection (CollectionConfig): Collection service configuration
        jwt (JWTConfig): JWT configuration

    Methods:
        from_yaml(): Loads configuration from YAML file
    """
    redis: RedisConfig
    app: AppConfig
    collection: CollectionConfig
    jwt: JWTConfig

    @classmethod
    def from_yaml(cls) -> 'Config':
        current_file = Path(__file__).resolve()
        main_dir = current_file.parent.parent.parent.parent
        with open(main_dir / "config.yml", "r") as file:
            config_dict = yaml.safe_load(file)
            return cls(**config_dict)
