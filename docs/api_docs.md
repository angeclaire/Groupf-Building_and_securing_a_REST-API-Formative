# MoMo REST API Documentation

Base URL: `http://localhost:8000`

All endpoints require HTTP Basic Authentication:

```text
Authorization: Basic <base64(username:password)>
```

Example credentials for local testing: `admin:momo2026`.

## GET /transactions

Returns all parsed or created transactions.

Request:

```powershell
curl.exe -u admin:momo2026 http://localhost:8000/transactions
```

Response: `200 OK`

```json
[
  {
    "id": 1,
    "transaction_type": "incoming_money",
    "amount": 2000,
    "sender": "Jane Smith",
    "receiver": null,
    "timestamp": "2024-05-10 16:30:51"
  }
]
```

## GET /transactions/{id}

Returns one transaction by integer ID.

Request:

```powershell
curl.exe -u admin:momo2026 http://localhost:8000/transactions/1
```

Response: `200 OK`

```json
{
  "id": 1,
  "transaction_type": "incoming_money",
  "amount": 2000,
  "sender": "Jane Smith",
  "timestamp": "2024-05-10 16:30:51"
}
```

Not found response: `404 Not Found`

```json
{"error":"Transaction 999 not found"}
```

## POST /transactions

Creates a transaction. The server assigns a new integer ID.

Request:

```powershell
curl.exe -u admin:momo2026 -X POST -H "Content-Type: application/json" -d "{\"transaction_type\":\"payment\",\"amount\":1500,\"receiver\":\"Test Shop\",\"timestamp\":\"2026-12-09 20:35:05\"}" http://localhost:8000/transactions
```

Response: `201 Created`

```json
{
  "id": 1692,
  "transaction_type": "payment",
  "amount": 1500,
  "receiver": "Test Shop",
  "timestamp": "2026-12-09 20:35:05"
}
```

## PUT /transactions/{id}

Updates fields on an existing transaction. The ID cannot be changed.

Request:

```powershell
curl.exe -u admin:momo2026 -X PUT -H "Content-Type: application/json" -d "{\"amount\":1750}" http://localhost:8000/transactions/1692
```

Response: `200 OK`

```json
{
  "id": 1692,
  "transaction_type": "payment",
  "amount": 1750,
  "receiver": "Test Shop"
}
```

## DELETE /transactions/{id}

Deletes one transaction.

Request:

```powershell
curl.exe -u admin:momo2026 -X DELETE http://localhost:8000/transactions/1692
```

Response: `200 OK`

```json
{"message":"Transaction 1692 deleted"}
```

## Error codes

| Status | Meaning |
|---|---|
| `200 OK` | Request succeeded |
| `201 Created` | Transaction created |
| `400 Bad Request` | Request body is missing or is not a JSON object |
| `401 Unauthorized` | Missing or invalid Basic Auth credentials |
| `404 Not Found` | Route or transaction does not exist |

Unauthorized response:

```json
{"error":"Unauthorized: invalid or missing credentials"}
```
