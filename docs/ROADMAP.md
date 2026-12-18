# StyleMarket implementation roadmap

**Start here after each phase** — Read the newest entry under [HANDOVER.md](HANDOVER.md) for delivered changes, actions you need to take and tests you can repeat. [Proposed delivery order](#proposed-delivery-order) lists future work.

**17 December 2026 · Phase 7 implemented locally · Phase 8 release readiness next.** [Architecture and schema](ARCHITECTURE.md) and [REST contracts](API.md) distinguish implemented foundations from future proposals. See the [Phase 7 handover](HANDOVER.md#test-a-customer-account) for testing instructions.

## Customer account update

Refreshed /customer using the approved artwork. Account links to /settings and /notifications. New follows can grant both simulated SMS purposes explicitly. Existing preferences survive retries. Guests skip refresh without a session cookie and Following no longer fetches consent settings. All 30 account, subscription and notification tests passed on isolated PostgreSQL.

## Phase 7 onboarding and alerts

Implemented skippable +255 registration and login, number replacement, separate consent history and per-store choices, queued arrivals and restocks, a local batch worker and confirmation-based unsubscribe. All 63 backend tests passed. See the [Phase 7 handover](HANDOVER.md#test-a-customer-account). Live SMS and account recovery require policy and provider review. Phase 8 remains pending.

## Phase 6.1 administration refinements

Added dashboard category management, user and catalog search, privacy-limited profiles, audit history, chart periods, personal settings, a separate location filter switch and unread inquiry markers. All 56 backend tests passed. Badge publication and customer submissions are deferred until the owner approves formal policies.

## Phase 6 engagement and administration

The administrator workspace uses a persistent top bar, sidebar and independent content scrolling. Seller applications are part of the same workspace. On small screens the sidebar opens as a drawer.

Implemented moderated comments, customer reports, private inquiries and replies, role-scoped inboxes, moderation holds, account and store status, overview counts and a rating filter setting. Local migrations and demo permissions are applied. 52 Django tests passed. No external mail is used. Customer phone verification, alerts and delivery monitoring remain future work.

## Phase 5.2 seller discovery

Audience navigation, brand and product search, category and location filters, rating thresholds and relevance ordering are implemented. The stores.0003 migration was applied. The implementation checks passed with 46 Django tests, frontend lint, type checking, production build and desktop and mobile browser checks. Future administration work includes the rating filter visibility setting.

## Storefront navigation update

Products is the default view with category and availability filters. Public collections have a dedicated tab and named subtabs. See the [navigation checks](HANDOVER.md#storefront-navigation-update).

## Phase 5.1 progress

Implemented the layered store profile, Products and About Seller navigation, stock labels and optional public specialty and location. Applied stores.0002. All 45 backend tests passed. Existing store data was preserved.

## Phase 5 progress

Public discovery, store collections, product options, media visibility and customer follows are implemented. The follow migration is applied. All 44 backend tests passed. Frontend lint, type checking and production build passed. Edge checks covered desktop and mobile discovery, variant filtering, registration screen, product and store navigation, customer login, follow persistence and unfollow. Local demo verification covers following while phone onboarding awaits Phase 7.

## Phase 4 progress (historical)

- Seller and reviewer success messages dismiss after five seconds. The collection editor explains optional membership.

- Owner confirmed manual approval, one store per seller, one TZS price per product and availability per size and color.
- Implemented seller application review, store suspension and profiles, private media, variants, products, collections and the /seller workspace. Public discovery remains in Phase 5.
- Three migrations applied, three demo stores and nine products added. Repeat seeding created no duplicates. All 36 tests passed alongside lint, type checks, production build and a browser product lifecycle check.

## Phase 3.1 progress (historical)

Created and verified three local sellers and one applicant. Repeat seeding preserved existing users and added no duplicates. All 27 tests passed. Store and catalog fixtures await their Phase 4 models.

## Phase 3 progress

- Follow-up on 17 December. Login renders immediately at / and /login, even during slow session restoration. Resend SMTP is opt-in. Local email files remain selected. See [email setup](HANDOVER.md#login-and-optional-resend-delivery).

- Standardized eight applications. Added Django email verification, applicant registration, password lifecycle, JWT sessions, role checks and account status management. No store permissions are granted by registration.
- Added a responsive Next.js account portal, typed client, reusable controls, guest entry and local email previews. Django admin was confirmed by the owner after Phase 2.
- Applied two additive migrations. All 19 backend tests, lint, TypeScript and production build passed. Browser smoke test passed. See [handover](HANDOVER.md) for limitations.
- Seller approval and ownership decisions resolved in Phase 4.

## Phase 2 progress (historical)

- Completed environment loading, local key generation, PostgreSQL settings, DRF baseline, dependency pins and frontend lint fixes. PostgreSQL 18 accepted connections on 127.0.0.1 port 5432. Django checks, three settings tests, dependency checks, lint, TypeScript and Next.js build passed.
- Approved eight Django apps and UUID accounts.User. Verified empty PostgreSQL database, passed nine isolated tests and applied 19 migrations. Admin sign-in tested using disposable credentials. Owner will create the permanent superuser locally. Git history unchanged.

## Inspection record (Phase 1 baseline)

All three project AGENTS.md files, both application trees, dependency declarations, design brief and all three reference PNGs reviewed. No prior architecture, API or roadmap files were present. The first inspection found an empty requirements file. On recheck, [REQUIREMENTS.md](REQUIREMENTS.md) contained the full project instructions. The drafts now use its eight required domains. The root README was empty.

| Area | Observed baseline | Impact and recommended next action |
| --- | --- | --- |
| Repository | Root Git has no HEAD. frontend/.git has its own history at 46c417a with existing changes to AGENTS.md, package files and untracked PostCSS config and scripts. | Adding the nested repo as-is risks a clone missing frontend contents. Decide on one repository with preserved frontend history or a properly configured submodule before staging. Preserve all local edits. |
| Django | backend/manage.py, config settings, ASGI and WSGI use config.settings. Only built-in apps and admin URL. Python 3.10.2 in backend/.venv. | No custom user, business apps, DRF, JWT library or PostgreSQL driver. Select a maintained Python patch/runtime and compatible dependencies before foundation work. |
| Database | SQLite settings, ignored zero-byte db.sqlite3. PostgreSQL 18.6 client under Program Files, psql absent from PATH. pg_isready -h localhost -p 5432 returned no response. Service inspection denied in sandbox. | Local default endpoint unconfirmed. Verify actual host, port, service, credentials, database ownership and existing schema before migration. No inference about remote databases. |
| Settings | backend/config/settings.py line 23 contains a generated secret. Debug enabled and hosts empty. Root ignores .env files and SQLite. | Replace generated key before sharing code. Use separate environment secrets and sanitized example settings. Prevent production startup with missing secrets. Restrict hosts, HTTPS and trusted proxy settings. |
| Frontend | Node 24.16.0, npm 11.13.0, Next 16.5.2, React and React DOM 19.3.1, TypeScript 5.9.3 strict with @/* alias, ESLint 10.17.0, Tailwind 4.3.3. Starter page, metadata, favicon, Geist variables and Arial body. | Retain App Router and lockfile. Add semantic tokens with approved UI work. Review cacheComponents and partialPrefetching against installed docs before private routes. |
| Windows build | scripts/next.cjs documents blocked native SWC and selects @next/swc-wasm-nodejs 16.5.2 and Webpack for dev/build. Turbopack CSS rules coexist with Tailwind PostCSS. | Keep wrapper until verified. Resolve scoped CommonJS lint issues, check CSS on Windows and other intended platforms, and verify Google font availability in clean builds. |
| Tests | No project test suite or frontend test script found. | Add tests with each domain. Use disposable PostgreSQL for integration tests after migration approval. |

### Checks performed

Backend commands used backend/.venv/Scripts/python.exe. Frontend commands ran from frontend/.

| Check | Result |
| --- | --- |
| python -m pip freeze and python -m pip check | Matches requirements.txt exactly. Django 5.2.20, asgiref 3.12.1, sqlparse 0.6.1, typing_extensions 4.16.0 and tzdata 2026.6. No broken requirements. |
| python manage.py check | Pass, zero issues |
| python manage.py check --deploy | Seven warnings. W004 HSTS, W008 HTTPS redirect, W009 generated key, W012 session cookie, W016 CSRF cookie, W018 debug, W020 hosts. Recheck using production settings after HTTPS is verified. |
| npm ls --depth=0 | All declared direct packages present, including both Tailwind plugins and Next ESLint config |
| node_modules/.bin/tsc.cmd --noEmit --incremental false | Pass with existing generated Next types |
| npm run lint | Fails. scripts/next.cjs lines 1 and 12 violate no-require-imports. postcss.config.mjs line 1 warns about anonymous default export. Limit any rule exception to the wrapper and name the PostCSS config. |

A fresh production build, runtime UI, clean install, vulnerability audit and database-backed tests remain unverified. Existing .next output is not evidence of a current successful build. Avoided regenerating framework files during inspection.

## Decisions for review

| When | Question | Recommended starting position and consequence |
| --- | --- | --- |
| Before repository integration | How should frontend history be managed? | Prefer one repository retaining existing history. Obtain explicit approval before reorganizing Git metadata. |
| Before live delivery | Which SMS provider, languages and recovery flow apply? | Allow guest browsing and skip. Require active account and verified +255 contact for alerts initially. No silent enrollment. |
| Before discovery | Which search facets and collection visibility rules apply? | Start with category, price, available sizes and colors for published products in active stores. |
| Before engagement | Who can post, moderate or read inquiries? How should abuse reports be handled? | Propose moderated public comments and private participant threads. Subscriptions cover following stores and receiving selected seller updates. Defer favorites, badges, separate seller news feeds and paid plans. |
| Before real contact collection | Which provider, audience, frequency, quiet hours, consent wording, retention and deletion rules apply? | Confirm frequency for followed-store alerts, opt-out channel and data handling. Review privacy notice, age restrictions and provider access before enabling collection. |

## Proposed delivery order

Each phase requires the prior exit checks. Update this record with actual results and outstanding risks as work proceeds.

| Phase | Deliverable | Exit checks |
| --- | --- | --- |
| 1 · Review | Inspection, reference analysis, architecture, schema, API and roadmap | Foundation design approved. |
| 2 · Foundation (complete) | Resolve environment and lint blockers, PostgreSQL access, settings, DRF, custom user and initial migration plan | All foundation checks passed. Separate Git integration decision remains open. |
| 3 · Access and UI foundation (complete) | Seller registration, verification, password management, JWT sessions, roles, account lifecycle, typed API client, design tokens, shared controls and guest navigation | Test revocation, CSRF, role escalation, private caching, keyboard navigation, responsive layouts and error handling. |
| 3.1 · Demo accounts (complete) | Development-only seed command, verified seller and applicant accounts | Confirm repeatability, no messages, local-only guards, sign-in and role separation. |
| 4 · Seller supply (complete) | Application review, seller dashboard, store profile, media, products, variants and collections | Demonstrate create through publish, archive and delete. Test cross-store reads, writes, nested IDs, media isolation and suspension. |
| 5 · Discovery (complete) | Latest products, categories, filters, search, seller directory, storefront, details and follows | Verify visibility, pagination, query counts, shareable URLs, follow idempotence and reference alignment across widths. |
| 6 · Engagement (implemented) | Comments, inquiries, store and product moderation, user management, statistics and monitoring dashboard | Test spam limits, participant isolation, safe rendering, moderation and audit records. |
| 7 · Onboarding and alerts | Optional onboarding with phone registration, verification, consent history, preferences, delivery worker and unsubscribe | Use a fake provider first. Test skip, expired codes, number changes, duplicate events, opt-out races, retries and suppression. Enable live sends only after policy review. |
| 8 · Release readiness | Deployment configuration, monitoring, backups, recovery, performance and accessibility review | Pass clean builds and integration tests, deployment checks, restore drill, permission matrix and owner acceptance. |

## Suggested AGENTS.md improvements

Recommendations only. Leave current instructions intact pending review.

- **Root** — Distinguish draft and approved documents with owner and date. Flag missing or empty authoritative files. Record repository topology, supported runtimes and reproducible validation commands. Require secret review before first commit.
- **Backend** — Make the initial migration approval gate explicit. Document the chosen user dependency pattern, PostgreSQL test isolation, deployment checks, object-level negative tests, privacy-safe logging and consent withdrawal tests.
- **Frontend** — Preserve generated Next.js guidance. Add the Windows wrapper rationale, exact lint/type/build commands, cache boundaries, responsive acceptance checks and precedence of written consent and scope rules over conflicting mockup details.


