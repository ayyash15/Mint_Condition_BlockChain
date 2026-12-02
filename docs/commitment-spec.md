# TerraLedger Commitment Spec v1

Shared contract between `backend/` (Python) and `blockchain-service/` (TypeScript).
Both implementations MUST pass `docs/test-vectors.json`.

## Formula
```
H_document = SHA-256(exact file bytes)                       -> lowercase hex
payload    = canonical JSON: keys sorted, no whitespace, UTF-8, no floats
             {"created_at","document_hash","event_id","event_type","prior_event_id","v":1}
H_event    = SHA-256(payload bytes)                          -> lowercase hex
secret     = 32 random bytes (CSPRNG), stored encrypted in backend only
C          = SHA-256( "TERRALEDGER-COMMIT-V1" (UTF-8) || secret (32 bytes) || H_event (32 raw bytes) )
```
Note: H_event is concatenated as **raw bytes**, not hex text.

## Responsibilities
- Backend: computes H_document, H_event, secret, C. Secret never leaves the backend.
- Blockchain service: receives only C + ref, submits tx, reports status, reads metadata back.

## On-chain metadata (label 7410, agreed)
```json
{ "7410": { "v": 1, "ref": "<event uuid>", "c": "<64-hex C>" } }
```
No document hashes, names, case IDs or personal data on-chain.

## Backend -> blockchain-service API
Header `X-Service-Key: <shared secret>`; service not publicly exposed.

| Method | Path | Body | Response |
|---|---|---|---|
| POST | /anchor | `{idempotency_key, commitment, ref}` | `202 {tx_id, status:"PENDING"}`; same key returns same tx |
| GET | /tx/{tx_id} | - | `{status: PENDING/CONFIRMED/FAILED, confirmations, block_height, failure_reason}` |
| GET | /tx/{tx_id}/metadata | - | `{label, c, ref}` read from chain |
| GET | /health | - | exists |

CONFIRMED = >= 5 confirmations on Preprod (default, configurable via env in the service).
`/anchor` idempotency: stored in the service (SQLite). Same key + same commitment returns the same tx; same key + different commitment returns `409`.

## Agreed
Label 7410, 5 confirmations, SQLite idempotency store, 409 on key reuse with different commitment.
