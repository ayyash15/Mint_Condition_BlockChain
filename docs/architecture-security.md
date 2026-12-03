# TerraLedger — Architecture and Security

## Components
| Component | Tech | Responsibility |
|---|---|---|
| Frontend | React, TypeScript | Professional workspace, verification screens, public report page |
| Backend | FastAPI, PostgreSQL | Auth, cases, documents, hashing, commitments, flags, reports |
| Object storage | MinIO / S3 | Original documents, private bucket |
| Blockchain service | TypeScript, Fastify | Builds, signs and submits Cardano transactions; reports status; reads metadata back |
| Cardano Preprod | via a Blockfrost-compatible API (Demeter) | Public record of commitments |

## Data flow (upload to verify)
1. User uploads a PDF. Backend checks type (PDF signature) and size (20 MB), computes `H_document = SHA-256(bytes)`, stores the file privately.
2. Backend builds the canonical event payload (sorted keys, no whitespace), `H_event = SHA-256(payload)`, a random 32-byte secret, and `C = SHA-256("TERRALEDGER-COMMIT-V1" || secret || H_event)`. Payload and encrypted secret stay in PostgreSQL.
3. Backend sends **only C and an opaque event reference** to the blockchain service (`POST /anchor`, shared service key, idempotent).
4. Service submits metadata label 7410 `{v, ref, c}`; backend polls status until CONFIRMED (5 confirmations by default).
5. Verification: re-upload a file, recompute the hash, compare. Independent check: recompute C from payload and secret, compare with the commitment read back from chain metadata.
Spec and test vectors: `docs/commitment-spec.md`, `docs/test-vectors.json` (both backend and service must pass them).

## What is public vs private
| On the public chain | Never on chain |
|---|---|
| Schema version, opaque event id, commitment C | Documents, document hashes, filenames, names, case ids, parcel details, secrets |

The random secret means a commitment cannot be matched to a known document by guessing.

## Security controls implemented
- **Tenant isolation:** every query is scoped to the user's organisation; other organisations get 404. Covered by tests (cases, documents, events, flags, verification).
- **Authentication:** bcrypt password hashes; signed JWT with expiry.
- **Secrets at rest:** event secrets encrypted with Fernet (key from environment, not in the repo).
- **Uploads:** PDF signature check, size limit, server-generated object keys (user filenames never used as paths).
- **Reports:** random 256-bit token shown once, only its SHA-256 stored; expiry and revocation enforced; the public view omits filenames, titles, parcel references and user data; raw files are never reachable from a QR link.
- **Service boundary:** blockchain service is called with a shared `X-Service-Key`, not exposed publicly; wallet keys and provider API key live only in its local `.env`; the wallet is a restricted Preprod test wallet; mainnet is blocked by a configuration safety lock.
- **Flags:** inconsistency rules ask for human review and are worded neutrally.

## Known limitations (be honest in the pitch)
- No rate limiting, MFA, malware scanning or full audit log yet.
- TLS, backups and secret management are deployment tasks, not part of the demo stack.
- Tables are created automatically at startup; there are no migrations.
- Integrity only: an unchanged file is not proof of authenticity or ownership.
- Metadata-only anchoring is not contract-enforced state; no Aiken validator in this MVP.
- Midnight is future work unless a real proof is built.

## Test evidence (to cite)
`pytest` in `backend/` (commitment vectors, tenant isolation, upload validation, anchoring idempotency, verification, reports, flags); `vitest` in `blockchain-service/`; `scripts/e2e_smoke.py` end-to-end run; real Preprod transaction id: **[fill in after the first anchor]**.
