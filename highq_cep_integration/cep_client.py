import re

import requests

VIACEP_URL = "https://viacep.com.br/ws/{cep}/json/"


def normalize_cep(raw: str) -> str:
    return re.sub(r"\D", "", raw or "")


def lookup_cep(cep: str) -> dict | None:
    """Consulta o CEP no ViaCEP e retorna os campos de endereco.

    Retorna None se o CEP for invalido ou nao encontrado.
    """
    digits = normalize_cep(cep)
    if len(digits) != 8:
        return None

    resp = requests.get(VIACEP_URL.format(cep=digits), timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if data.get("erro"):
        return None

    return {
        "street": data.get("logradouro", ""),
        "neighborhood": data.get("bairro", ""),
        "city": data.get("localidade", ""),
        "state": data.get("uf", ""),
    }
