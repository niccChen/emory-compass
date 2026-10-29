# Session recovery and saved-card status — 2026-10-28

> Delivery note: this report is included with the session recovery, guest migration and saved-state fixes. Statements about uncommitted/unpushed work below describe the original acceptance checkpoint. The final validation is 371 backend passed (1 skipped, 1 historical xfailed), 38 frontend passed, TypeScript and production build passed. See [boundary acceptance](BOUNDARY_ACCEPTANCE_2026-10-28.md) for the latest behavior and verification limits.

> Subsequent update: the user requested guest-chat migration implementation. See [Guest conversation migration](GUEST_CHAT_MIGRATION_2026-10-28.md) for the new local code and its current acceptance status. The final guest-behavior section below records the earlier pre-implementation finding.

## Current state

Base: `main` / `001db84` (previously pushed). This follow-up is local, uncommitted and not pushed. The two fixes, guest browser acceptance and live account-A persistence checks are complete. The user logged in manually. The user has no second test account, so live second-account isolation was not performed; physical cross-device checks remain untested. Do not request passwords or copy account identifiers into logs.

## Behavior and implementation

- Previously a missing/expired session ID could silently become a new search, losing referents; explicit comparisons instead failed. `SearchSessionExpiredError` now yields HTTP 409 with `detail.code=search_session_expired` before assets/models run. Explicit `action=new_search` still starts fresh directly.
- Ask and HomeChat restore current public catalog IDs and the existing query/clarification context on that specific error, then retry the original query, action, selected IDs and name choices **once**. Other validation errors are not retried. A second expiry or restore failure is shown; drafts/history remain. Account/conversation epochs stop replay after the owner changes.
- A root saved-record provider reads a single batch of catalog IDs for the current owner. Guest status comes from local storage; account status comes from an owner-filtered Supabase query under RLS. No private notes or external-opportunity details are loaded just to render card buttons.
- Card status rehydrates after navigation/reload and refreshes on successful save/removal/import, browser storage events, focus and visibility. Auth changes clear the previous owner's set immediately; request revisions discard stale reads. A successful save updates shared state without an older read undoing it. Save operations check the expected owner before writing.
- Buttons show checking/saving status, retain Retry save on failure, and use the current My Space label. Query failures do not invent a saved flag; a later save remains an idempotent upsert. This is refresh-based synchronization, not cross-device realtime subscription.

## Verification completed

- `make check`: **371 backend passed, 1 skipped, 1 historical xfailed**; **21 frontend passed**; TypeScript and production build passed.
- New backend tests prove expiry is detected before assets/model calls, explicit new search works, structured API expiry restores and replays comparison in original order, and foreign selections remain rejected.
- New frontend tests cover one retry only, identical replay payload, no retry on other errors/new search, owner changes before/during restore, restore failure, guest reload, owner-specific saved IDs, expected-owner write rejection, duplicate-save idempotency and mutation notifications.
- Storage/account tests use a Supabase test double. They are not live multi-account RLS verification.
- Real browser: existing guest Anita Corbett card showed Saved on returning to Ask; saving Robert Liu immediately changed the second button to Saved; My Space showed two saved records; both buttons remained Saved after SPA navigation and a full reload.
- Controlled fault injection: touched this checkout's existing uvicorn reload-watched source without changing its contents, observed the API listener child change and `/api/health` recover. On the **unchanged page**, selected Corbett/Liu and compared: the conversation went from 4 to 5 turns, with a correct two-person comparison and no expired-session error. A second controlled reload verified an ordinary lab-link follow-up: 6 to 7 turns, both lab URLs and both saved flags preserved. No page refresh was used to recover either failure; full refresh was separately tested for saved-status persistence.
- Browser proof, logs and the source manifest are local ignored artifacts in `evaluation/runs/session-saved-state-2026-10-28/`.
- No new overall accuracy claim: this change did not rerun the paid 28-question answer-quality regression. The previous 16/16 + 12/12 result belongs to the earlier tested source, not automatically to every later edit. This session tested the changed recovery/storage behavior directly.

## Live account A acceptance completed

The user signed in manually. No account email, UID, password, token or private profile values were recorded. Only synthetic QA content and public catalog names were used in persisted verification artifacts.

- Verified Corbett/Liu guest catalog saves were visible in the signed-in plan, and the earlier completed guest QA task remained completed after import.
- Created one synthetic external opportunity titled **QA ACCOUNT A — sync check 2026-10-28**, with example.org URL, synthetic organization/notes and deadline 2026-11-10. Updated its state to Preparing and its notes; another fully loaded page read the updated state, notes and deadline.
- Created **QA ACCOUNT A — verify reload**, due 2026-11-05; completed it; refreshed the full page and found it in Completed. Edited only this new task's title to **QA ACCOUNT A — verify reload (edited)** and date to 2026-11-06. Another page read that title/date and checked completion state.
- Created a separate account conversation with synthetic prompt **Find Joyce Ho — QA sync 2026-10-28**. Saved it by switching to a new workspace, reopened it from account history, and asked whether the professor has a listed lab website. Joyce Ho was preserved and the missing lab URL explained. Another account page read the same two-turn conversation.
- In the signed-in Explore page, individually filtered Corbett and Liu; each card showed a disabled Saved button, confirming that the account-specific catalog IDs drive status after the guest import.
- Existing plan entries and prior conversations were not manually edited or removed. This is not a byte-by-byte before/after audit of all existing account data; no private baseline snapshot was taken.
- The synthetic opportunity, completed edited task and two-turn QA conversation remain in account A for review. No real application or outreach was sent. Removal was not performed.
- Account proof is a screenshot of only the synthetic opportunity card, excluding the account header/profile and other saved records. Boolean results are in ignored `evaluation/runs/session-saved-state-2026-10-28/account-a-results.json`.
- Application source hashes still match the 371-backend/21-frontend tested version. No new source edits were needed during account-A testing; no additional general answer-accuracy percentage is inferred.

## Remaining account acceptance

The user confirmed no second test account is available. Live B isolation remains untested; do not keep asking for the same unavailable account. If a second account becomes available later, check that A's exact synthetic opportunity/task and QA history marker are absent, that card status comes from B's own saved set, and that stale A work is not rendered under B. Do not interpret a matching public professor save as a leak if B independently saved that professor; use the unique QA markers for isolation checks.

These are browser UI/persistence checks. A separate security assessment would be needed to certify all RLS policies against adversarial requests; UI absence alone is not that certification. Actual physical cross-device persistence needs the user's other device. Two tabs on this computer are not two physical devices.

Do not log passwords, tokens, private email addresses, real student conversation snapshots or broad account data. Use only new, labeled QA records for further mutations and do not delete existing records.

## Reproduce

```bash
make check
```

Keep an Ask page open with a valid search, restart this checkout's API or trigger its existing reload watcher, and compare/refine/ask a contextual follow-up without refreshing the page. Observe one completed turn and preserved subjects. For saved status, save a public record, navigate between My Space and Ask/Explore, and reload; then verify with the signed-in owner's actual storage after the user logs in.

## Confirmed guest-to-account behavior

The user asked whether starting as a guest and then signing in moves both chats and saved cards into the account. Current behavior was rechecked against source and two targeted passing storage tests:

- Saved catalog cards, manually added external opportunities, related tasks/status/notes/deadlines: imported by `importLocalItems()` when authenticated My Space activates in the same browser. Successful import clears the local plan; upserts avoid duplicate catalog saves. The real account-A import of two professor saves and the completed guest QA task was observed earlier.
- Guest Ask conversations: kept under browser guest history and **not automatically imported** into the signed-in account. Account activation loads only that account's history. The separate-history test confirms this distinction.
- Homepage temporary chat: local component state is reset on owner changes, and its handoff is owner-specific. It has no automatic guest-to-account migration guarantee.

Therefore the complete “try chatting and saving without login, then carry both into the account” experience is **not yet implemented**. Chat migration remains an implementation gap; this verification did not silently migrate existing guest history or change the product's ownership rules. The targeted storage tests passed with test doubles; the chat-import absence is a source/contract finding, not a newly performed live logout/login experiment.
