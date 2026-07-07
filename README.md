# highq-cep-integration

Script de polling que observa um iSheet do HighQ, e quando encontra uma
linha com CEP preenchido (e ainda sem endereço), consulta o
[ViaCEP](https://viacep.com.br) e atualiza as colunas de logradouro,
bairro, cidade e UF na mesma linha.

Endpoints, payloads e fluxo OAuth2 testados de ponta a ponta contra o
tenant real (`giaccio 5.11.1`, isheet 1119) — não é apenas baseado no
swagger.json, o formato de request/response da API diverge do spec
publicado em vários pontos (ver seção de descobertas abaixo).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edite `.env`:

- `HIGHQ_CLIENT_ID` / `HIGHQ_CLIENT_SECRET` / `HIGHQ_REDIRECT_URI`: dados do
  app OAuth2 registrado no HighQ (ver seção abaixo).
- `HIGHQ_ISHEET_ID`: ID do iSheet alvo.
- `CEP_FIELD`, `STREET_FIELD`, `NEIGHBORHOOD_FIELD`, `CITY_FIELD`,
  `STATE_FIELD`: **título exato** de cada coluna, como aparece no HighQ
  (o script resolve o título para o `columnID` automaticamente chamando
  `GET /{version}/isheets/{isheetid}/columns`).

## 1. Registrar um app OAuth2 no HighQ (uma vez)

A API usa OAuth2 `authorization_code`. É preciso registrar um app OAuth
no admin do seu tenant HighQ para obter `client_id`/`client_secret` e
cadastrar um `redirect_uri` (pode ser algo como `http://localhost:8765/callback`,
não precisa responder de verdade — você só vai copiar o código da URL).
Não tenho acesso a essa tela de admin para confirmar o caminho exato;
procure por algo como "OAuth Clients"/"API Access"/"REST API" nas
configurações do tenant.

## 2. Gerar o refresh_token (uma vez)

```bash
python -m highq_cep_integration.get_token
```

Isso imprime uma URL de autorização. Abra no navegador logado no HighQ,
autorize o app, e você será redirecionado para o `redirect_uri` com
`?code=...` na URL (a página pode dar erro de conexão se o redirect_uri
não responder de verdade — sem problema, o que importa é o `code` na
barra de endereço). Cole a URL completa (ou só o `code`) de volta no
terminal. O `refresh_token` é salvo em `token_cache.json` e usado
automaticamente pelo poller dali em diante — não precisa repetir esse
passo a não ser que o refresh_token seja revogado.

## 3. Rodar o poller

```bash
python -m highq_cep_integration.poller
```

Na inicialização ele busca as colunas do iSheet e resolve os títulos
configurados (`CEP_FIELD` etc.) para os `columnID`s reais. Se algum
título não bater, o erro lista todas as colunas disponíveis no iSheet
para você corrigir o `.env`.

## Descobertas reais (diferem do swagger.json publicado)

Validado com uma escrita de teste real (CEP `01310100` no item 12278 do
iSheet 1119, autorizada previamente):

- A API responde em **XML por padrão**; é obrigatório mandar
  `Accept: application/json` (já feito em `_headers()`).
- `expires_in` no token endpoint vem como **string**, não int — o
  cliente já converte com `int(...)`.
- O refresh_token do HighQ é **de uso único** (rotaciona a cada
  renovação). O cliente salva o novo token em `token_cache.json`
  automaticamente; se ver 403 no refresh, o token anterior já foi
  consumido e é preciso rodar `get_token.py` de novo.
- GET `/items` retorna `{"isheet": {"head", "recordcount", "metadata",
  "data": {"item": [...]}}}` — não o formato flat `{item, nextStartPos}`
  do swagger. Paginação é feita com `recordcount` (total) + `offset`,
  não um cursor `nextStartPos`.
- Cada coluna de um item usa a chave **`attributecolumnid`** (não
  `columnid`) e, para colunas de texto simples, o valor fica em
  `rawdata.value` (string) — não `rawdata.text` (array), como o schema
  `ColumnDBO` sugeria.
- O PUT de update exige exatamente esse mesmo formato
  (`attributecolumnid` + `rawdata.value`); usar `columnid` retorna 403
  com a mensagem `"O attributecolumnid é obrigatório"`.
- `GET /isheets/{isheetid}/columns` retorna a chave **`column`**
  (array), não `columns` como o schema `columnListDBO` descrevia.

## Por que polling (e não webhook)

Optamos por polling porque não exige configurar um workflow/webhook no
HighQ nem expor um serviço publicamente. A desvantagem é que a
atualização não é instantânea — o intervalo é controlado por
`POLL_INTERVAL_SECONDS` no `.env`. Se depois você quiser reação
instantânea, dá para configurar uma regra de workflow no iSheet que
chame um webhook (endpoint HTTP que recebe o evento e roda a mesma
lógica de `process_once`), eliminando a espera do polling.
