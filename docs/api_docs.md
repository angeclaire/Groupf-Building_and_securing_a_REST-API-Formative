# MoMo REST API Documentation

Base URL: `http://localhost:8000`

## Authentication

Every endpoint requires HTTP Basic Authentication. The client sends:

```text
Authorization: Basic <base64(username:password)>
```

You choose the username and password when you start the server (see the README). A request with missing or wrong credentials gets `401 Unauthorized` with the header `WWW-Authenticate: Basic realm="MoMo API"`.

In the examples, replace `YOUR_PASSWORD` with your password. POST and PUT examples escape quotes for Windows PowerShell 5.1.

## Transaction fields

| Field | Type | POST | Description |
|---|---|---|---|
| `id` | integer | set by server | Unique ID, cannot be changed |
| `transaction_type` | text | required | `payment`, `transfer`, `incoming_money`, `bank_deposit`, `withdrawal`, `third_party_payment`, `airtime_bundle`, `reversal`, `reversal_initiated`, `failed_transaction`, `one_time_password`, `other` |
| `amount` | whole number, 0 or more | required | Amount in RWF |
| `fee` | whole number or null | optional | Fee in RWF |
| `balance_after` | whole number or null | optional | Balance after the transaction |
| `sender` | text or null | optional | `account_holder` means the phone owner |
| `receiver` | text or null | optional | `account_holder` means the phone owner |
| `timestamp` | text or null | optional | `YYYY-MM-DD HH:MM:SS`, Rwanda time |
| `transaction_id` | text or null | optional | Mobile money reference |
| `body` | text | optional | Original SMS text |

Parsed records also keep the original SMS attributes (`address`, `date`, `readable_date` and so on). These are read-only.

## GET /transactions

Returns every transaction as a JSON array.

Request

```powershell
curl.exe -u "admin:YOUR_PASSWORD" http://localhost:8000/transactions
```

Response `200 OK` (shortened to one record and its main fields)

```json
[
  {"id": 2, "transaction_type": "payment", "amount": 1000, "fee": 0, "balance_after": 1000,
   "sender": "account_holder", "receiver": "Jane Smith",
   "timestamp": "2024-05-10 16:31:39", "transaction_id": "73214484437"}
]
```

Errors

| Error | When | Response body |
|---|---|---|
| 401 Unauthorized | Missing or wrong credentials | `{"error":"Unauthorized: invalid or missing credentials"}` |

## GET /transactions/{id}

Returns one transaction.

Request

```powershell
curl.exe -u "admin:YOUR_PASSWORD" http://localhost:8000/transactions/2
```

Response `200 OK` (main fields)

```json
{"id": 2, "transaction_type": "payment", "amount": 1000, "fee": 0, "balance_after": 1000,
 "sender": "account_holder", "receiver": "Jane Smith",
 "timestamp": "2024-05-10 16:31:39", "transaction_id": "73214484437"}
```

Errors

| Error | When | Response body |
|---|---|---|
| 401 Unauthorized | Missing or wrong credentials | `{"error":"Unauthorized: invalid or missing credentials"}` |
| 404 Not Found | No transaction with that ID | `{"error":"Transaction 999999 not found"}` |

## POST /transactions

Creates a transaction. The server assigns the `id` and returns a `Location` header.

Request

```powershell
curl.exe -u "admin:YOUR_PASSWORD" -H "Content-Type: application/json" -d "{\"transaction_type\":\"payment\",\"amount\":1500,\"receiver\":\"Test Shop\"}" http://localhost:8000/transactions
```

Response `201 Created`, `Location: /transactions/1692`

```json
{"transaction_type": "payment", "amount": 1500, "fee": null, "balance_after": null,
 "sender": null, "receiver": "Test Shop", "timestamp": null, "transaction_id": null, "id": 1692}
```

Errors

| Error | When | Response body |
|---|---|---|
| 401 Unauthorized | Missing or wrong credentials | `{"error":"Unauthorized: invalid or missing credentials"}` |
| 400 Bad Request | Body is not a non-empty JSON object, or is over 10,000 bytes | `{"error":"Request body must be a non-empty JSON object"}` |
| 400 Bad Request | A required field is missing | `{"error":"Missing required field(s): amount"}` |
| 400 Bad Request | Wrong type or negative number | `{"error":"amount must be a whole number, 0 or more"}` |
| 400 Bad Request | Unknown field | `{"error":"Unknown field(s): banana"}` |
| 405 Method Not Allowed | POST sent to `/transactions/{id}` | `{"error":"Method not allowed. Use: GET, PUT, DELETE"}` |

## PUT /transactions/{id}

Updates only the fields you send. The `id` cannot be changed.

Request (use the ID returned by POST)

```powershell
curl.exe -u "admin:YOUR_PASSWORD" -X PUT -H "Content-Type: application/json" -d "{\"amount\":1750}" http://localhost:8000/transactions/1692
```

Response `200 OK`

```json
{"transaction_type": "payment", "amount": 1750, "fee": null, "balance_after": null,
 "sender": null, "receiver": "Test Shop", "timestamp": null, "transaction_id": null, "id": 1692}
```

Errors

| Error | When | Response body |
|---|---|---|
| 401 Unauthorized | Missing or wrong credentials | `{"error":"Unauthorized: invalid or missing credentials"}` |
| 404 Not Found | No transaction with that ID | `{"error":"Transaction 999999 not found"}` |
| 400 Bad Request | Invalid body, field or value | `{"error":"amount must be a whole number, 0 or more"}` |
| 405 Method Not Allowed | PUT sent to `/transactions` | `{"error":"Method not allowed. Use: GET, POST"}` |

## DELETE /transactions/{id}

Deletes one transaction.

Request

```powershell
curl.exe -u "admin:YOUR_PASSWORD" -X DELETE http://localhost:8000/transactions/1692
```

Response `200 OK`

```json
{"message": "Transaction 1692 deleted"}
```

Errors

| Error | When | Response body |
|---|---|---|
| 401 Unauthorized | Missing or wrong credentials | `{"error":"Unauthorized: invalid or missing credentials"}` |
| 404 Not Found | No transaction with that ID | `{"error":"Transaction 999999 not found"}` |
| 405 Method Not Allowed | DELETE sent to `/transactions` | `{"error":"Method not allowed. Use: GET, POST"}` |

## Status codes

| Status | Meaning |
|---|---|
| 200 OK | Request succeeded |
| 201 Created | Transaction created |
| 400 Bad Request | Invalid request body |
| 401 Unauthorized | Missing or wrong credentials |
| 404 Not Found | Unknown route or transaction |
| 405 Method Not Allowed | Method not supported on this route |

Data is held in memory, so changes are lost when the server restarts.
