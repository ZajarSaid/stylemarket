# StyleMarket REST API proposal

Phase 7 · The implemented routes are listed below. Django staff admin remains at /admin/. Confirmed constraints are versioned DRF endpoints, server-side validation, JWT, RBAC, ownership, protected contacts, consent, pagination, filtering, search and sorting. Other routes and future policies remain proposals subject to [architecture](ARCHITECTURE.md) and [owner decisions](ROADMAP.md).

## Conventions

Prefix every path with /api/v1/. Use trailing slashes, JSON snake_case, UUID identifiers, RFC 3339 UTC timestamps and decimal strings with ISO currency codes. Request fields marked ? are optional. PATCH accepts a subset of writable fields. Reject unknown fields and read-only attributes. Return a single resource directly or a paginated list. POST creation returns 201, reads and updates 200, successful deletes 204 without a body. Exceptions appear below.

Use page (default 1) and page_size (default 24, maximum 60). Allow only documented filters and sort values. Break ties by id. Example GET /api/v1/products/?category=shirts&available=true&sort=newest

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [{
    "id": "50e03865-a36d-48f5-8c1b-9238bdce0372",
    "store": {"slug": "sample-store", "name": "Sample Store"},
    "title": "Cotton shirt",
    "price": "45000.00",
    "currency": "TZS",
    "available": true,
    "thumbnail": "/media/sample.jpg",
    "comment_count": 0
  }]
}
```

Next and previous are relative URLs or null. TZS is required. Reject other currency codes. For errors return a stable machine code, safe message, field arrays and correlation ID.

```json
{"error":{"code":"validation_error","message":"Check the highlighted fields.","fields":{"price":["Enter a positive amount."]},"request_id":"req_123"}}
```

Use 400 validation, 401 missing/expired/revoked credentials, 403 role or CSRF failure, 404 absent or outside permitted scope, 409 conflicting state or uniqueness, 413 oversized upload, 415 unsupported content, 429 throttling with Retry-After and 503 temporary dependency failure. Never echo credentials, phone numbers, raw exceptions or private record existence.

## Phase 7 local contract

Under /api/v1/ the challenge routes accept phone in +255 format followed by 6 or 7 and eight digits. Verification accepts challenge_id (UUID) and code (six-digit string). Requests return 202 with challenge_id and expires_in=300. No code or phone is returned. Invalid proofs return 400, throttling returns 429 and disabled simulation returns 403. Use the existing CSRF bootstrap for guest posts and Bearer authorization for me/ routes.

GET me/consents/ and successful preference or consent PUTs return channel (sms), policy_version (local-v1), masked_phone (nullable) and two objects named arrival and restock. Each contains granted, stores (selected slugs) and changed_at (nullable timestamp). Send JSON booleans. POST unsubscribe/ takes token from the URL fragment and returns 204 even on repeat confirmation of the same grant.

## Authentication and customer privacy

**Live in Phase 3** — GET auth/csrf/ and me/, POST auth/register/, auth/verify/, auth/login/, auth/refresh/, auth/logout/ and all three password routes below. PATCH admin/users/{id}/ accepts only an active boolean and returns id and active. Requires active staff with accounts.change_user or administration.manage_status. Self, staff and superuser targets are denied. Status changes are audited. The Phase 4 seller routes below are also live. See the later sections for subsequent phases.

Django uses the /api/v1/ prefix with trailing slashes. The Next.js client uses paths without the terminal slash and the rewrite supplies it. Use the masked CSRF token in X-CSRFToken and retain the CSRF cookie for credential requests. Send Authorization Bearer for me/, password changes and status management. Refresh and logout use sm_refresh. Email delivery defaults to local files in development. EMAIL_DELIVERY=resend selects SMTP. Registration and reset requests retain the generic 202 response on SMTP failures. Verification and reset links carry single-use tokens in URL fragments and expire after 30 minutes.

Customer phone registration and verification are required capabilities. The me/ routes assume an active account for durable follows and contact enrollment. Guests can skip onboarding and browse without an API write. Customers sign in or register by phone OTP. Only verified customers can follow, post comments or open inquiries. A plain follow grants no marketing consent. Explicitly choosing Follow & allow SMS alerts enables both purposes for the new seller in the same transaction.

| Method and path | Access and input | Result |
| --- | --- | --- |
| GET auth/csrf/ | Browser | 200 masked csrf_token, CSRF cookie and has_session (refresh cookie presence only, never proof of authentication) |
| POST auth/register/ | Prospective seller, email only | 202 generic response. No store privileges |
| POST auth/verify/ | token, display_alias, new_password | 204 verified applicant |
| POST auth/password/change/ | Active user, current_password, new_password | 204 revoke existing sessions |
| POST auth/password/reset/ | email | 202 generic response by email |
| POST auth/password/reset/confirm/ | token, new_password | 204 revoke existing sessions |
| POST auth/login/ | Verified applicant, seller or administrator, email, password | 200 access_token, expires_in and refresh cookie |
| POST auth/customer/challenges/ | Guest, phone in E.164 | 202 challenge_id and expiry without revealing registration status |
| POST auth/customer/verify/ | Guest, challenge_id and one-time code | 200 authenticate or create a passwordless customer after verification, issue session unless deactivated. No marketing grant. |
| POST auth/refresh/ | Refresh cookie, empty body | 200 new token pair using login transport |
| POST auth/logout/ | Refresh cookie, empty body | Revoke session and clear cookie, 204 |
| GET me/ | Active user | id, email, display_alias, roles |
| POST me/contact/challenges/ | Self, phone in E.164 | 202 challenge_id and expires_in |
| POST me/contact/verify/ | Self, challenge_id, code | 200 replacement access_token, expires_in and refresh cookie. Revokes prior sessions. |
| GET me/consents/ | Self | Own latest purpose, channel, granted, policy_version and changed_at |
| PUT me/consents/{purpose}/ | Self, channel, granted, policy_version | 200 current decision. Grant requires verified contact and current disclosure. Withdrawal requires no new consent. |
| POST unsubscribe/ | Scoped opaque token in body | 204 idempotent withdrawal without login. Link opens confirmation, GET never mutates. |

Implemented using PyJWT with HS256, issuer stylemarket and audience stylemarket-web. Secure cookies are enabled outside local debug mode. Return a five-minute access JWT in the body for memory-only Bearer use. Set a rotating seven-day refresh JWT in a host-only Secure, HttpOnly, SameSite=Lax cookie scoped to /api/v1/auth/. Store session and token digests server-side. Pin signing algorithm, verify signature, issuer, audience, type, expiry, sub, sid and jti. Serialize rotation and revoke the session on replay. Coordinate client refreshes and retry once. Revoke on logout, credential reset or deactivation. Check live session and account status on protected requests. Never authorize solely from token roles.

Explicitly enforce Django CSRF and origin checks on unsafe cookie and credential endpoints including login, registration, refresh and logout. Send X-CSRFToken from bootstrap. Use no-store on auth and personal responses. Keep JWT keys separate from Django secrets. Throttle login and challenges by account, destination and IP. Bind one-use hashed codes to challenge, number, purpose and user when known, expire after five minutes and cap attempts. Verification cannot opt anyone into marketing.

## Phase 5.2 seller discovery

GET store-filters/ returns categories with slug, name and distinct store count, and locations with location and count. Counts cover visible stores and published products. Blank locations are excluded.

GET stores/ accepts repeated category slugs and location values. Match any selected value within each group and require all groups. Audience accepts men, women or kids. min_rating accepts 3.5, 4, 4.0 or 4.5 and compares the unrounded average. Search q accepts up to 120 characters and covers store name, brands, description, specialty and published product titles, descriptions and category names.

Store responses include audiences (list), brands (string), rating (nullable average) and rating_count. Seller edits accept up to three audiences and a brands string up to 250 characters. Ratings have no public write endpoint.

## Phase 6.1 live contracts

All admin routes require active staff and the corresponding permission. Search uses q on admin/users/, admin/products/, admin/stores/, admin/comments/ and admin/history/. Lists use standard pagination.

| Request | Contract |
| --- | --- |
| GET or POST admin/categories/ | manage_categories. List id, name, slug and products count. Create with name, 80 characters maximum. |
| PATCH or DELETE admin/categories/{id}/ | Rename with name, preserving slug. Delete returns 204 or 400 if referenced. |
| GET admin/users/{id}/profile/ | manage_status. Non-staff profile, role and activity counts with optional store summary. |
| GET admin/history/ | view_history. Actor alias, action, type, target ID, timestamp and detail. |
| GET admin/activity/?days=7 | view_statistics. Array of UTC daily totals for comments, inquiries and stores. Accepts 7, 14 or 30. |
| PATCH admin/profile/ | view_statistics. Update own display_alias only. Password changes use auth/password/change/. |
| POST inquiries/{id}/read/ | Participant sends through with a message UUID from this thread. Returns 204. Inquiry summaries include unread. |
| GET settings/ and PATCH admin/settings/ | Read both booleans or update rating_filter and/or location_filter. Unknown keys are rejected. |

## Phase 6 live contracts

All engagement writes require an authenticated participant. Customers must be verified. The API rejects unexpected input and limits engagement writes to 12 attempts per authenticated account per minute. A throttled request returns 429. Product summaries and detail include comment_count for visible comments by active accounts.

| Request | Contract |
| --- | --- |
| POST products/{id}/comments/ | body up to 600 characters. Returns 201 with state pending. Public GET returns only visible rows. |
| POST comments/{id}/report/ | reason up to 300 characters. Returns 204. One report per customer per visible comment by another user. |
| POST products/{id}/inquiries/ | body up to 1500 characters. Returns 201 with thread summary. |
| GET me/inquiries/ and seller/inquiries/ | Paginated id, product_id, title, store, created_at, updated_at, last_sender and state open or closed. |
| GET inquiries/{id}/ | Summary plus ordered messages with id, sender (customer or seller), body and created_at. Nonparticipants receive 404. |
| POST inquiries/{id}/replies/ | body up to 1500 characters. Returns 201 with message. Closed threads reject replies. |
| GET admin/comments/ | Optional state pending, visible, hidden or reported. Each row includes open report reasons. |
| GET settings/ and PATCH admin/settings/ | Public read and staff write of rating_filter boolean. Disabled filters ignore min_rating. |
| GET admin/statistics/ | sellers, customers, stores, products, applications, pending, reports and inquiries. No private message bodies. |

Moderation PATCH requires a reason of 1 to 400 characters and the decision field listed below. Comment decisions resolve open reports. Product holds override seller publication. Account status uses the existing active-only payload. Store queue states are active and suspended. Product queue states are draft, published, archived and hidden. Lists use the standard pagination envelope.

## Discovery and engagement

**Live in Phase 5** — Categories, stores, products, media and follow membership. Comments and inquiries went live in Phase 6. Alerts remain proposed. Public lists and me/follows/ return count, next, previous and results. Store categories are slugs. Store summaries, details and seller profiles include public specialty (80 characters) and location (100 characters). Both are optional strings. PATCH an empty string to clear either field. Empty collections are omitted. Collection pages use seller order unless sort is explicit. Other products default to newest. Availability filters apply to matching options. The summary available flag describes the whole product. A reversed price range returns 400.

GET media/{id}/ rechecks active seller, store and public attachment before serving JPEG bytes. Hidden files return 404. Browser requests through Next.js omit the trailing slash because its rewrite adds it.

Public reads include only visible resources under active stores and owners. Use separate authenticated requests for personal state.

| Method and path | Input and scope | Result |
| --- | --- | --- |
| GET categories/ | Public | id, slug, name |
| GET stores/ | Public, q, audience, category, location, min_rating, sort=relevant (default), name or newest | id, slug, name, description, cover_url, logo_url, follower_count, product_count, category slugs |
| GET stores/{slug}/ | Public | Store summary plus approved public_contact and collections with id, slug, name |
| GET products/ | Public, q, store slug, category slug, collection UUID, available, size, color, min_price, max_price, sort=newest, price_asc or price_desc | Product summaries as above. Apply option filters to the same variant. |
| GET products/{id}/ | Public | Summary plus description, category, ordered images with url and alt, variants with id, size, color, available, and store public_contact |
| GET me/follows/ | Self | Visible followed store summaries, newest follow first |
| PUT or DELETE me/follows/{slug}/ | Verified customer, {} or {"sms_consent":"local-v1"} on PUT, no body on DELETE | 200 slug, following=true, alerts_enabled reflecting existing preferences or 204 on DELETE. Both idempotent |
| PUT me/follows/{slug}/alerts/{purpose}/ | Self, enabled boolean | 200 preference. Enabling requires follow and matching active consent. |
| GET or POST products/{id}/comments/ | Public read, signed-in create with body | id, display_alias, body, created_at, state. Only approved comments appear publicly. |
| POST products/{id}/inquiries/ | Signed-in, body | Private thread with id, product_id, state, created_at |
| GET me/inquiries/ or GET seller/inquiries/ | Sender or authorized owner respectively | Scoped thread summaries |
| GET inquiries/{id}/ or POST inquiries/{id}/replies/ | Participants only, reply requires body | Thread with ordered messages or created reply, sender role and timestamp |

Purposes are arrival and restock. SMS is simulated locally. A repeated follow preserves existing preferences. Unsubscribe suppresses the selected purpose across stores. Never publish follower lists or attach customer contact fields to messages. Set text limits and moderation rules before opening user-generated content.

## Seller and administration

**Live in Phase 4** — All seller/, seller-applications/, me/seller-application/ and admin/applications/ routes listed below. Also GET seller/categories/ and GET seller/media/{id}/. Phase 6 implements the administration routes below. Django admin manages category names and store suspension. Public discovery is live.

- Submit as an active verified applicant. The latest application includes reason, submitted_at and decided_at. No previous submission returns 204. Duplicates and repeated decisions return 409. For reviews, decision must be approve or reject. Provide a nonempty reason for rejection. Approval creates one store and assigns the seller group. Rejected applicants may resubmit.
- Store fields are id, name, slug, description, public_contact, logo_id, cover_id and active. Null media IDs clear images. Contact is explicitly supplied by the seller. Never substitute private account data.
- Upload one file and alt per multipart request. Accepted formats are still JPEG, PNG and WebP up to 5 MiB and 16 million pixels. Read the returned media URL with a bearer token. Cross-store lookups return 404. Invalid nested media, variants or membership references return 400.
- Lists use DRF page numbers with 24 results per page. Seller products accept q, state (draft, published, archived), category slug, available (true or false) and sort (newest, title, price_asc, price_desc). The summary object contains unfiltered total, published, drafts and sold_out counts for this store. Products include category {id, name, slug}, ordered image_ids, variants, available, state, price, currency, published_at and updated_at.
- Product drafts require a title, category_id, positive price and 1–100 options with available booleans. Currency defaults to TZS. At most eight images. Publishing without images returns 409. PATCH with variants replaces the full list, so keep the IDs of retained options. PATCH for a single option returns the updated product. Collection product_ids follows display order and accepts up to 500 distinct products.


Use the authenticated owner's store for seller routes. Scope every lookup, nested image and collection reference to that store. Reject owner, role, reviewer, state and aggregate fields on ordinary writes. Use dedicated transition endpoints.

| Method and path | Access and payload | Result |
| --- | --- | --- |
| POST seller-applications/ and GET me/seller-application/ | Active applicant, proposed_name on create | Own id, proposed_name, state |
| GET or PATCH seller/store/ | Seller, name, description, specialty, audiences, brands, location, public_contact, cover_id, logo_id | Own store and state |
| POST seller/media/ | Seller, multipart file and alt | 201 owned media id and safe URL after validation |
| GET or POST seller/products/ | Seller, optional state filter on list. Create with title, description, category_id, price, currency, variants, image_ids | Own list including drafts or created draft |
| DELETE seller/products/{id}/ | Owner, no body | 204 soft delete, remove from discovery and suppress future sends |
| GET or PATCH seller/products/{id}/ | Seller, same writable fields as create | Private product detail with state and variant IDs |
| PATCH seller/products/{id}/variants/{variant_id}/ | Seller, available boolean | Updated variant and derived product availability |
| POST seller/products/{id}/publish/ or archive/ under same product | Seller, empty body | 200 updated state, repeat is a no-op |
| GET or POST seller/collections/ and PATCH seller/collections/{id}/ | Seller, name and ordered product_ids | Collection id, slug, name and ordered membership |
| GET admin/users/ | User management permission, role and active filters | Paginated id, display_alias, roles and status for customer and seller management |
| GET admin/stores/ or GET admin/products/ | Respective moderation permission, state filter | Paginated moderation summaries, including hidden items |
| PATCH admin/products/{id}/ | Product moderator, hidden boolean and reason | Audited moderation state independent of seller publication. A seller cannot override a moderation hold. |
| GET admin/statistics/ | Reporting permission | Aggregate seller, customer, store and published product counts, pending reviews, open reports and total inquiries |
| GET admin/applications/ and POST admin/applications/{id}/decision/ | Application reviewer, decision approve or reject and reason | Pending list or 200 reviewed application |
| PATCH admin/stores/{id}/ | Respective suspension permission, active boolean and reason | Audited state summary |
| PATCH admin/comments/{id}/ | Moderator, state visible or hidden and reason | Audited moderation summary |

Example product write, with illustrative IDs.

```json
{
  "title":"Cotton shirt","description":"Relaxed fit",
  "category_id":"bfd132bc-2864-4ad7-9a75-ec98da3a8169",
  "price":"45000.00","currency":"TZS",
  "variants":[{"size":"M","color":"Blue","available":true}],
  "image_ids":["119bb7ab-0fd9-41e8-8311-90249d8bcb17"]
}
```

Validate the whole payload before committing. Omitted arrays remain unchanged. Supplied arrays replace membership atomically, with existing variant IDs checked against the parent. Require unique option combinations. Validate actual image type, dimensions and size, re-encode, strip metadata and isolate unpublished files. Track uploads in stores.Media with id, store, file, alt and created_at. Link approved uploads to image positions, logo and cover. The prune_media command targets unreferenced uploads older than 24 hours.

## Contract tests before release

Test anonymous access, inactive accounts, stale roles, foreign parent and child IDs, guessed unpublished URLs, unauthorized field injection, CSRF, refresh replay and logout. Assert no contact leakage in payloads, errors, logs or caches. Cover duplicate follows, invalid transitions, concurrent restocks, rollback, unsubscribe during retries, pagination ties and empty lists. Publish a versioned OpenAPI description alongside implementation and check frontend types against it.

