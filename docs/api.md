# TerraLedger Backend API (v0.2)

Base URL (local): `http://localhost:8000` · Interactive docs: `/docs` (Swagger, try every call there)
Auth: `Authorization: Bearer <access_token>` on everything except login and `/api/public/*`.
Errors: `{"detail": "message"}` with 401 (not logged in), 404 (not found / other organisation), 400/413/422 (bad input), 502 (blockchain service down), 410 (public report expired/revoked).
Test login: `notary@terraledger.test` / `ChangeMe123!`

## Auth
`POST /api/auth/login` `{ "email", "password" }` -> `{ access_token, token_type, user:{id,full_name,email,role,organisation:{id,name}} }`
`GET /api/auth/me` -> same `user` object

## Cases
`POST /api/cases` `{ parcel_ref, title, case_type? }` -> 201 `{ id, case_reference, parcel_ref, title, case_type, status, created_at, document_count }`
`GET /api/cases?limit=50&offset=0` -> `{ total, items:[case...] }`
`GET /api/cases/{id}` -> case
`GET /api/cases/{id}/documents` -> `[document...]`
`GET /api/cases/{id}/timeline` -> `{ case, events:[{ event_id, event_type, created_at, actor, document, commitment, prior_event_id, anchor }] }`
 - `anchor` is `null` until anchored, else `{ id, tx_id, network, status: PENDING|CONFIRMED|FAILED, submitted_at, confirmed_at, failure_reason }`

## Documents
`POST /api/cases/{id}/documents` multipart form: `file` (PDF, max 20 MB), `document_type?` (default `deed`), `supersedes_document_id?`
-> 201 `{ document:{id,filename,sha256_hash,document_type,uploaded_at,...}, event:{id,commitment,...}, next }`
Hash is computed by the backend. Upload creates a verification event; call anchor next.

## Anchoring
`POST /api/events/{event_id}/anchor` -> 202 transaction `{ id, event_id, network, tx_id, status, ... }` (safe to call twice)
`GET /api/blockchain/transactions/{id}` -> transaction (+ `stale: true` if the chain service is unreachable). `id` is the transaction `id` above, not the Cardano `tx_id`. Poll every few seconds while `PENDING`.
Cardano explorer link (Preprod): `https://preprod.cardanoscan.io/transaction/{tx_id}`

## Verification (logged in)
`POST /api/verification/check` multipart: `file`, `document_id?`
- with `document_id`: `result` = `MATCH` | `MISMATCH`
- without: `result` = `MATCH` | `NOT_FOUND` (searches the organisation)
-> `{ result, computed_hash, stored_hash, matches:[{ document_id, filename, case_reference, uploaded_at, superseded_by, commitment_valid, anchor }] }`

## Reports and public verification
`POST /api/cases/{id}/reports` `{ expiry_days? = 30 }` -> 201 `{ report_id, token, verify_url, qr_png_data_url, expires_at }` (token shown once; `qr_png_data_url` works directly in an `<img src>`)
`POST /api/reports/{id}/revoke`
Public, no login (this is the page the QR code opens: route `/verify/:token` in the frontend):
`GET /api/public/verify/{token}` -> `{ organisation, case_reference, generated_at, expires_at, documents:[{document_type, sha256_hash, uploaded_at, anchor}], disclaimer }`
`POST /api/public/verify/{token}/check` multipart `file` -> `{ result: MATCH|NOT_FOUND, computed_hash, document_type?, uploaded_at?, anchor? }`
