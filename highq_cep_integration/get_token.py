"""Passo unico: troca um login interativo por um refresh_token.

Rode:
    python -m highq_cep_integration.get_token

Isso imprime uma URL de autorizacao. Abra-a no navegador, faca login no
HighQ, autorize o app e voce sera redirecionado para o seu redirect_uri
com "?code=...". Cole a URL completa (ou so o code) de volta aqui.
O refresh_token obtido e salvo em HIGHQ_TOKEN_CACHE_FILE (token_cache.json)
e usado automaticamente pelo poller dai em diante.
"""

import urllib.parse

import requests

from .config import load_config
from .token_store import save_token_cache


def extract_code(user_input: str) -> str:
    user_input = user_input.strip()
    if "code=" in user_input:
        parsed = urllib.parse.urlparse(user_input)
        query = urllib.parse.parse_qs(parsed.query)
        if "code" in query:
            return query["code"][0]
    return user_input


def main() -> None:
    config = load_config()

    params = {
        "response_type": "code",
        "client_id": config.client_id,
        "redirect_uri": config.redirect_uri,
    }
    authorize_url = f"{config.authorize_url}?{urllib.parse.urlencode(params)}"

    print("Abra esta URL no navegador, logado no HighQ, e autorize o app:\n")
    print(authorize_url)
    print()
    user_input = input(
        "Cole aqui a URL completa para onde foi redirecionado (ou so o valor do 'code'): "
    )
    code = extract_code(user_input)

    resp = requests.post(
        config.token_url,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.redirect_uri,
            "client_id": config.client_id,
            "client_secret": config.client_secret,
        },
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()

    refresh_token = payload.get("refresh_token")
    if not refresh_token:
        print("Resposta do token endpoint nao trouxe refresh_token:")
        print(payload)
        return

    save_token_cache(config.token_cache_file, {"refresh_token": refresh_token})
    print(f"\nrefresh_token salvo em {config.token_cache_file}.")
    print("Pode rodar o poller normalmente agora.")


if __name__ == "__main__":
    main()
