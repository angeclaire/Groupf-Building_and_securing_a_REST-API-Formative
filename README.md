# Building and Securing a REST API

A plain-Python REST API for browsing and managing transaction records parsed from `data/modified_sms_v2.xml`.

## Requirements

- Python 3.9 or newer
- No third-party packages

## Setup

```powershell
cd C:\Users\DELL\Desktop\Groupf-Building_and_securing_a_REST-API-Formative
python dsa\parse_xml.py data\modified_sms_v2.xml
python api\server.py
```

The API listens on `http://localhost:8000`. Basic Auth credentials default to `admin` / `momo2026` for local testing. Override them before starting the server:

```powershell
$env:API_USERNAME="admin"
$env:API_PASSWORD="a-long-local-test-password"
python api\server.py
```

## Test the API

```powershell
curl.exe -u admin:momo2026 http://localhost:8000/transactions
curl.exe -u admin:momo2026 http://localhost:8000/transactions/1
curl.exe -u admin:momo2026 -H "Content-Type: application/json" -d "{\"transaction_type\":\"payment\",\"amount\":1500,\"receiver\":\"Test Shop\"}" http://localhost:8000/transactions
curl.exe -u admin:momo2026 -X PUT -H "Content-Type: application/json" -d "{\"amount\":1750}" http://localhost:8000/transactions/1692
curl.exe -u admin:momo2026 -X DELETE http://localhost:8000/transactions/1692
curl.exe -u wrong:wrong http://localhost:8000/transactions
```

The `PUT` example is for a record created by `POST`. Replace `1692` with the ID returned by `POST`.

## DSA benchmark

```powershell
python dsa\dsa_comparison.py data\modified_sms_v2.xml
```

The measured results are saved to `dsa/results.txt`.

## Project structure

- `api/server.py` - HTTP server and CRUD endpoints
- `dsa/parse_xml.py` - XML-to-JSON parser
- `dsa/dsa_comparison.py` - linear, dictionary, and binary search benchmark
- `docs/api_docs.md` - endpoint documentation
- `screenshots/` - authenticated and unauthorized API test evidence
- `reports/` - PDF report and team participation sheet
