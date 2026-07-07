import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    base_url: str
    authorize_url: str
    token_url: str
    client_id: str
    client_secret: str
    redirect_uri: str
    refresh_token: str
    token_cache_file: str
    isheet_id: str
    items_api_version: str
    columns_api_version: str
    cep_field: str
    street_field: str
    neighborhood_field: str
    city_field: str
    state_field: str
    poll_interval_seconds: int
    state_file: str


def load_config() -> Config:
    return Config(
        base_url=os.environ.get("HIGHQ_BASE_URL", "https://giaccio.highq.com/giaccio/api").rstrip("/"),
        authorize_url=os.environ.get(
            "HIGHQ_AUTHORIZE_URL", "https://giaccio.highq.com/giaccio/authorize.action"
        ),
        token_url=os.environ.get(
            "HIGHQ_TOKEN_URL", "https://giaccio.highq.com/giaccio/api/oauth2/token"
        ),
        client_id=os.environ["HIGHQ_CLIENT_ID"],
        client_secret=os.environ["HIGHQ_CLIENT_SECRET"],
        redirect_uri=os.environ["HIGHQ_REDIRECT_URI"],
        refresh_token=os.environ.get("HIGHQ_REFRESH_TOKEN", ""),
        token_cache_file=os.environ.get("HIGHQ_TOKEN_CACHE_FILE", "token_cache.json"),
        isheet_id=os.environ["HIGHQ_ISHEET_ID"],
        items_api_version=os.environ.get("HIGHQ_ITEMS_API_VERSION", "3"),
        columns_api_version=os.environ.get("HIGHQ_COLUMNS_API_VERSION", "1"),
        cep_field=os.environ.get("CEP_FIELD", "CEP"),
        street_field=os.environ.get("STREET_FIELD", "Logradouro"),
        neighborhood_field=os.environ.get("NEIGHBORHOOD_FIELD", "Bairro"),
        city_field=os.environ.get("CITY_FIELD", "Cidade"),
        state_field=os.environ.get("STATE_FIELD", "UF"),
        poll_interval_seconds=int(os.environ.get("POLL_INTERVAL_SECONDS", "30")),
        state_file=os.environ.get("STATE_FILE", "state.json"),
    )
