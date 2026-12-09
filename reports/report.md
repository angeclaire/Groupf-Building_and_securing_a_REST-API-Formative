# Building and Securing a REST API

## 1. Introduction to API security

This project exposes mobile-money SMS records through a small REST API built with Python's `http.server`. It uses Basic Authentication to require credentials on every CRUD endpoint. HTTP Basic Auth encodes the username and password in Base64; Base64 is encoding, not encryption. Credentials can be exposed by unencrypted HTTP, browser/network logging, or credential reuse. For this reason, local testing should use environment-provided credentials and a strong password, while production should use HTTPS. Recommended alternatives are JWT with short-lived access tokens and OAuth 2.0/OpenID Connect with a trusted identity provider.

## 2. Data parsing

`dsa/parse_xml.py` uses `xml.etree.ElementTree` to read 1691 `<sms>` records. It preserves SMS attributes and extracted XML elements, then adds `transaction_type`, `amount`, `fee`, `balance_after`, `sender`, `receiver`, `timestamp`, `transaction_id`, and a unique integer `id`. The resulting records are JSON-ready dictionaries.

## 3. REST endpoint documentation

See `docs/api_docs.md` for method, request, response, and error-code documentation.

## 4. DSA comparison

`dsa/dsa_comparison.py` implements:

- Linear search: scans each transaction until the ID is found, O(n).
- Dictionary lookup: builds `id -> transaction`, then gets a value by key, O(1) average.
- Binary search: bonus comparison, using sorted IDs, O(log n).

The benchmark was run for 20 records and larger datasets, including the 1691 parsed records. Results are in `dsa/results.txt`. In the latest 20-record average lookup case, dictionary lookup was about 6.1 times faster than linear search. At 1691 records, it was about 512 times faster for average IDs. These are environment-dependent timing measurements, not guarantees.

Dictionary lookup is faster because a hash table computes an index from the key instead of comparing each list element in sequence. Linear search is O(n) and binary search is O(log n). Binary search is useful for sorted immutable data, while a balanced tree or database index is preferable for large persistent datasets that require range queries or frequent changes.

## 5. Testing

Test screenshots and curl evidence should be in `screenshots/`. The test cases cover authenticated GET, rejected credentials, and successful POST, PUT, and DELETE operations.

## 6. Basic Auth limitations and alternatives

Basic Auth sends reusable credentials on every request and provides no fine-grained revocation or expiry. It also lacks server-issued scopes and has no standardized refresh mechanism. JWT can provide scoped, short-lived tokens that are easy for APIs to validate, but it requires secure key and token lifecycle management. OAuth 2.0 and OpenID Connect are stronger options for applications that need delegated access, third-party login, scopes, refresh tokens, and centralized identity management. Both alternatives must be served over HTTPS.
