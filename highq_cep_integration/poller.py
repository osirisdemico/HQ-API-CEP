import logging
import time

from .cep_client import lookup_cep, normalize_cep
from .config import load_config
from .highq_client import HighQClient
from .state import load_state, save_state

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("highq-cep-poller")


def resolve_columns(client: HighQClient, config) -> dict:
    columns = client.get_columns()
    by_title = {c["title"].strip().lower(): c["columnID"] for c in columns if c.get("title")}

    wanted = {
        "cep": config.cep_field,
        "street": config.street_field,
        "neighborhood": config.neighborhood_field,
        "city": config.city_field,
        "state": config.state_field,
    }
    resolved = {}
    missing = []
    for key, title in wanted.items():
        columnid = by_title.get(title.strip().lower())
        if columnid is None:
            missing.append(title)
        else:
            resolved[key] = columnid

    if missing:
        available = sorted(c["title"] for c in columns if c.get("title"))
        raise RuntimeError(
            f"Colunas nao encontradas no iSheet: {missing}. "
            f"Colunas disponiveis: {available}"
        )

    return resolved


def extract_value(item: dict, columnid: int) -> str:
    for col in item.get("column", []):
        if col.get("attributecolumnid") == str(columnid):
            return (col.get("rawdata") or {}).get("value") or ""
    return ""


def process_once(client: HighQClient, config, columnids: dict, state: dict) -> None:
    count = 0
    for item in client.iter_items():
        count += 1
        item_id = str(item.get("itemid"))

        cep_raw = extract_value(item, columnids["cep"])
        if not cep_raw:
            continue

        cep = normalize_cep(cep_raw)
        if not cep:
            continue

        if state.get(item_id) == cep:
            continue  # este CEP ja foi processado para esta linha

        address = lookup_cep(cep)
        if address is None:
            log.warning("CEP invalido ou nao encontrado na linha %s: %s", item_id, cep_raw)
            continue

        client.update_item(
            item_id,
            {
                columnids["street"]: address["street"],
                columnids["neighborhood"]: address["neighborhood"],
                columnids["city"]: address["city"],
                columnids["state"]: address["state"],
            },
        )
        state[item_id] = cep
        log.info("linha %s atualizada para CEP %s", item_id, cep)

    log.info("linhas verificadas neste ciclo: %d", count)


def main() -> None:
    config = load_config()
    client = HighQClient(config)
    columnids = resolve_columns(client, config)
    log.info("colunas resolvidas: %s", columnids)

    state = load_state(config.state_file)

    log.info("iniciando polling a cada %ss", config.poll_interval_seconds)
    while True:
        try:
            process_once(client, config, columnids, state)
            save_state(config.state_file, state)
        except Exception:
            log.exception("erro durante o ciclo de polling")
        time.sleep(config.poll_interval_seconds)


if __name__ == "__main__":
    main()
