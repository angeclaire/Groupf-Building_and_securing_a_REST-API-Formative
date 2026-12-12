# Building and Securing a REST API

A plain-Python REST API for MoMo SMS transactions parsed from `data/modified_sms_v2.xml`.

## Requirements

- Python 3.9 or newer
- No third-party packages to run the API (`reportlab` only to rebuild the PDF report)

## Setup

Run from the project folder:

```powershell
python dsa\parse_xml.py         # writes data\modified_sms_v2.json
python api\server.py
```

The server asks you to type a username and password (the password stays hidden while you type). Use the same ones in curl or Postman. The API runs at `http://localhost:8000`.

## Try it

In a second terminal:

```powershell
curl.exe -u "admin:YOUR_PASSWORD" http://localhost:8000/transactions/1
curl.exe -u wrong:wrong http://localhost:8000/transactions
```

Every endpoint, with examples and error codes, is in [docs/api_docs.md](docs/api_docs.md).

## Tests

```powershell
python -m unittest -v test_api
```

## Search comparison (DSA)

```powershell
python dsa\dsa_comparison.py
```

Results are saved to `dsa/results.txt`.

## Rebuild the PDF report

Run this after the search comparison, so the report shows the latest results:

```powershell
pip install reportlab
python generate_report_assets.py
```

## Testing and validation (Nwando)

The API was tested with curl and Postman; screenshots are in `screenshots/`.

- A request with wrong credentials returned `401 Unauthorized`.
- A GET with valid credentials returned the parsed transactions.
- POST created a new transaction, PUT updated it and DELETE removed it.

## Project structure

| Path | Contents |
|---|---|
| `api/server.py` | HTTP server, CRUD endpoints, Basic Auth |
| `dsa/parse_xml.py` | XML to JSON parser |
| `dsa/dsa_comparison.py` | Linear, dictionary and binary search comparison |
| `docs/api_docs.md` | Endpoint documentation |
| `screenshots/` | Test evidence |
| `reports/` | PDF report |

## Team participation sheet

https://docs.google.com/spreadsheets/d/1s17FfecGjRNMoA7ZmGBeyBj9Q13SSCO1zpcH4GmqFZs/edit?usp=sharing_eip_se_dm&ts=6b1cf0ec
