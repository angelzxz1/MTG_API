from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    scryfall_base_url: str = "https://api.scryfall.com"
    edhrec_base_url: str = "https://json.edhrec.com"
    request_timeout: int = 30
    # Fraction of total budget allocated to non-basic lands
    land_budget_ratio: float = 0.25

    class Config:
        env_file = ".env"


settings = Settings()
