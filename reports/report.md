# Building and Securing a REST API

## 1. Introduction to API security

An API lets other programs read and change data, so each request must be checked. Our API serves mobile money SMS records, which include names, amounts and balances. Four ideas matter:

- **Authentication:** confirming who is calling.
- **Authorisation:** deciding what that caller may do.
- **Encryption in transit:** HTTPS stops others on the network reading requests.
- **Input validation:** rejecting bad or unexpected data.

We implemented Basic Authentication on every CRUD endpoint, kept credentials out of the source code, compared them in constant time and validated request bodies. We did not implement roles, HTTPS or rate limiting, so this API is suitable for local use only.

## 2. Data parsing

`dsa/parse_xml.py` uses `xml.etree.ElementTree` to read 1691 SMS records. It keeps the original SMS attributes and uses regular expressions on the message text to add `transaction_type`, `amount`, `fee`, `balance_after`, `sender`, `receiver`, `timestamp`, `transaction_id` and a unique `id`. A field is null when the message does not contain it. One-time password messages are labelled separately because they are not transactions.

<!-- include: docs -->

## 4. Results of DSA comparison

We searched by ID with linear search, dictionary lookup and binary search, using 20 records and then all 1691.

<!-- include: results -->

**Why is dictionary lookup faster?** A dictionary is a hash table. It computes a hash of the ID and goes almost directly to the record, so the time stays about the same as the data grows: O(1) on average. Linear search compares records one by one, so its time grows with the number of records: O(n).

**Another option.** Binary search on a sorted list takes O(log n). On 20 records it is only slightly faster than linear search, but the gap widens with more data. A balanced search tree or a database B-tree index keeps O(log n) lookups while also supporting insertions and range queries, such as all transactions between two dates.

## 5. Reflection on Basic Auth limitations

Basic Auth is weak for these reasons:

- The password is only Base64 encoded, which anyone can reverse. Without HTTPS it is effectively plain text.
- The same long-lived password is sent with every request, so there are many chances to capture it.
- Credentials do not expire, and one client cannot be revoked without changing the shared password.
- There are no scopes or roles: whoever has the password can read and delete everything.
- There is no built-in limit on repeated password guesses and no multi-factor authentication.

| Feature | Basic Auth | JWT | OAuth 2.0 |
|---|---|---|---|
| Password sent | Every request | Only at login | Only to the authorisation server |
| Expiry | None | Built in | Short-lived access tokens |
| Scopes | None | Custom claims | Built in |
| Revocation | Change password | Needs a deny list or short expiry | Revoke refresh tokens |

**Our recommendation:** use OAuth 2.0 (with OpenID Connect for user login) for mobile and web clients, because users never give their password to the client app. JWT is a token format that can carry the access token; it is signed, not encrypted, so it must not hold secrets. Both still require HTTPS.

## 6. Testing and validation

<!-- include: screenshots -->
