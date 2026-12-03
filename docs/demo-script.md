# TerraLedger — 4-minute demo script

Uses `sample-data/` (fictional). Rehearse twice. **Pre-record a fallback video** (the finale needs one) and keep one already-confirmed Preprod transaction open in a browser tab in case the network is slow.

## Setup before you start
- `docker compose up` running; blockchain service running; logged in as the demo notary; browser zoom 125%.
- One confirmed transaction from a rehearsal bookmarked on `preprod.cardanoscan.io`.
- Files on the desktop: `deed_original.pdf`, `deed_tampered.pdf`.
- Start from an empty case list (or delete rehearsal cases) so the screen is clean.

## Script
| Time | Screen | Say | Show |
|---|---|---|---|
| 0:00–0:45 | Title, then problem | "Property professionals in Sri Lanka can't easily prove a deed is unchanged or when a check was done. Evidence is scattered across offices and paper. TerraLedger is a verification workspace that sits beside the existing process; it doesn't replace the notary or the Registrar." | One slide: problem, who uses it (notaries), who pays (subscription). |
| 0:45–1:15 | Create case, upload | "A notary opens a case and uploads the deed. The file goes to private storage; we compute its SHA-256 fingerprint." | New case, upload `deed_original.pdf`, hash shown. |
| 1:15–1:45 | Anchor | "We build an event, add a random secret and commit to it. Only that commitment, 64 characters, goes to Cardano. No document, no names, no hash of the deed." | Click anchor, status PENDING to CONFIRMED, open the explorer link, point at metadata label 7410. |
| 1:45–2:15 | Tamper check | "Now someone hands us a copy with one figure changed: Rs 4.5 million became 1.5 million." | Verify `deed_original.pdf` = **MATCH**; verify `deed_tampered.pdf` = **MISMATCH**; click independent on-chain check = VERIFIED. |
| 2:15–2:40 | Conflict flag | "The same deed turns up in a second case. We flag it for human review. We never accuse anyone or decide ownership." | Upload the original into case 2; flag appears; resolve it with a note. |
| 2:40–3:00 | Report and QR | "The notary shares a report. The QR opens a limited public page: no filenames, no personal data, expires, can be revoked." | Generate report, scan the QR on a phone, drop a file on the public page = MATCH. |
| 3:00–3:20 | Midnight | Say honestly whether it was built. If not: "Midnight is scoped future work for proving a review claim privately; we did not simulate it." | One sentence only. |
| 3:20–4:00 | Business and close | "B2B subscription: LKR 3,000 individual, 8,000 small firm. [Interview findings: n offices, what they said.] We prove integrity, not ownership, and need no government integration to start." | Interview numbers from `docs/adoption-brief.md` section 7. |

## Likely judge questions
- **Why blockchain, not just a database?** A separately verifiable record of the commitment that other organisations can check without trusting our database. It proves a commitment existed, not that the document is true.
- **What if you lose the secret?** The commitment can no longer be opened by us. Secrets are encrypted at rest and backed up with the database.
- **Does the chain expose anything?** Only schema version, an opaque event id and the commitment.
- **Can a notary fake an anchor?** The anchor timestamp comes from the chain; the content proves only what was committed.
- **Is this legal proof?** No. It supports integrity evidence; legal examination continues as normal.
- **Who pays and why would they stay?** Offices pay for time saved and evidence history; interview findings back it (cite real numbers only).

## Recording checklist
- [ ] 2–4 minutes, audio clear, no secrets or API keys visible (hide `.env`, wallet words, browser tabs).
- [ ] Real transaction id shown and checked on the explorer.
- [ ] Mismatch shown on screen, not just described.
- [ ] Limits stated: integrity, not ownership; testnet only.
- [ ] Final file exported and uploaded before **14 Dec, 12 noon**; backup copy on a USB stick and phone for the finale.
