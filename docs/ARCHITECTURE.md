# StyleMarket architecture review

## Phase 7 implementation

The current local implementation supersedes the earlier proposals below. A challenge holds a Fernet-encrypted number, keyed lookup and salted-by-ID keyed code digest. Keys are derived separately from CONTACT_SECRET. Only successful verification creates a Contact. A conditional unique constraint permits one current contact per user. Number replacement retires and clears the prior contact, withdraws grants and revokes sessions. Guest verification and signed-in changes use distinct challenge ownership. The simulator requires debug mode, demo data enabled and a local secret.

ConsentEvent records grants and withdrawals. A Preference links a Follow to a particular grant. Product changes serialize under the existing store lock and create Event and Delivery rows in the same transaction. The worker locks the contact, checks current eligibility and visibility again and uses a stable delivery UUID for each simulated file. A signed grant link requires POST confirmation. Off-site delivery, production throttling, key rotation, recovery, automated file and challenge cleanup, retention policy and provider reconciliation remain release work.

17 December 2026 · Phase 7 · Customer accounts and simulated SMS implemented. Later workflows remain proposals unless explicitly approved.

## Phase 6.1 implementation

The dashboard uses named permissions for category management and activity history. Categories preserve their slug when renamed and cannot be deleted while referenced. History projects selected Django LogEntry records without raw object representations or private conversation contents. User profile reads return counts and an optional store summary. Charts aggregate new records by UTC calendar day.

A message has one recipient in the two-party inquiry model. Opening a conversation marks incoming messages through the latest displayed message timestamp as read. Loading the inbox alone leaves unread markers intact.

**Deferred policy decisions** — The applied schema includes reserved verification and review fields. No public badge, customer review write route, verification action or activation switch is exposed. Existing recorded store scores remain separate from product comments. Location and rating filters can be toggled independently.

## Phase 6 implementation

Django engagement owns Comment, Report, Inquiry and Message. Public comments start pending and support review, hiding and reporting. Conversation reads require the verified sender or active seller owner. Store suspension hides threads. An unavailable product makes its history read-only. Messages identify sides by role. The API never adds a phone number, login email or user identifier to the thread. Participants can still type personal information in free text.

Administration owns ProductHold and PlatformSettings. A hold is independent of seller edits. Shared publication selectors apply it to discovery, public media and engagement. Staff permissions separate account status, catalog moderation, comment moderation, statistics and settings. The demo admin receives specific permissions without general Django user editing. Django LogEntry records decisions in the same transaction as state changes. The rating filter defaults on.

Next.js serves /administration and /inquiries. The dashboard uses a viewport grid with persistent navigation and a scrolling main pane. Section links use the section query parameter. The application reviewer shares this layout with the activity overview and moderation queues. Phase 6.1 also adds category management to the custom dashboard. Session-protected requests use the JWT client. The Phase 6 flows send no mail. Inboxes use manual refresh. Review retention rules and provide shared throttle storage before a multi-process production deployment.

## Phase 5.2 seller discovery

The directory ranks exact seller names first, then name or brand matches, followed by published product count, follower count, name and UUID. Seller-managed audiences and brands drive search and filters.

StoreRating allows one integer score from 1 to 5 per customer and store. Public summaries expose only the average and count from active verified customers, excluding store owners. Staff entry of genuine feedback is an interim workflow. Public submissions and filter visibility settings remain future work.

## Phase 5.1 storefront

The storefront layers a public store profile over the cover. Products opens by default with independent search and category and availability filters. About Seller preserves product filters in the URL. Collections appears only for public collections, with one subtab per collection. The collection UUID identifies the selected collection in the URL. The About view skips product queries and displays the full description and public contact. The seller controls optional specialty and general business location independently of catalog categories. Missing fields are omitted. Only the owner may edit them through the seller API. No verification badge, alert control or updates feed is implied by store approval.

## Phase 5 implementation

Next.js serves public discovery at /, /sellers, /sellers/[slug] and /products/[id]. Account entry points are /login and /register. The market feature streams uncached public Django reads under Suspense. Filters live in query strings. Public media bypasses the image optimizer to recheck visibility. Missing logos use store initials and missing covers use category artwork. Personal state at /following uses the existing JWT client.

Django stores.selectors restricts discovery to active stores with active seller owners. Published, dated, undeleted products drive category tags, counts and visible collections. catalog.discovery matches variant filters using a single option. subscriptions.Follow uniquely links a user and store. Suspension hides membership without deleting it. Public counts exclude inactive and unverified customers.

**Phase 7 eligibility** — Active customer membership and a current verified contact are required for following, counts, inquiries and comment submission. The local demo fixture has a simulated contact.

## Authority and scope

[REQUIREMENTS.md](REQUIREMENTS.md) now provides the business scope. Read it alongside [root instructions](../AGENTS.md), [backend instructions](../backend/AGENTS.md), [frontend instructions](../frontend/AGENTS.md) and the [design brief](design/DESIGN_SYSTEM.md). The images guide presentation. They cannot establish eligibility, consent, pricing or authorization rules. See [roadmap](ROADMAP.md) for inspection evidence and decisions, and [API](API.md) for proposed wire contracts.

**Confirmed** — Preserve both installations. Use a modular Django monolith, DRF, PostgreSQL, a custom user before auth migrations, versioned APIs, JWT, RBAC and server-side ownership. Next.js App Router with TypeScript and Tailwind consumes Django. Protect contacts, obtain explicit notification consent, support unfollow and unsubscribe, and prevent duplicate sends.

**Confirmed experience** — Skippable +255 onboarding with phone registration and verification, arrivals and restocks, product and seller discovery, categories, filters, sorting, following, seller recruitment, storefronts with collections and seller contacts, product variants, availability, comments and inquiries, seller management and administration. Exclude carts, checkout, payments, orders and unsupported ratings.

**Approved organization** — One registered Django app per domain. Accounts, stores and catalog have active domain models.

**Confirmed domain coverage** — Accounts covers seller registration, verification, passwords and account status. Stores, Catalog and Engagement cover storefronts, product management including deletion and TZS pricing, comments and inquiries. Customers covers optional onboarding and phone registration, verification and consent. Subscriptions covers followed stores and updates from selected sellers. Notifications requires background delivery. Administration covers sellers, customers, account status, store and product moderation, statistics and monitoring.

## Runtime and module boundaries

The registered apps are accounts, stores, catalog, customers, subscriptions, engagement, notifications and administration. Keep Django staff admin separate from the planned Next.js administration dashboard.

Serve one HTTPS origin. Route /api/v1/ and restricted Django admin to Django, pages to Next.js. Use the same routing locally where possible. Avoid broad CORS. Public Server Components read DRF directly through a configured internal URL. Private browser requests use the same-origin API. Keep personalized data out of shared caches. One PostgreSQL database and one Django deployment initially. Add a worker using the same code and database when delivery is approved.

Keep backend/config for settings, URLs, ASGI and WSGI. Implement each domain inside its registered app. Each app owns its tables, migrations, query functions, write services, policies, serializers, routes and tests. Views parse requests and call services. Scope queries before lookup, validate fields in serializers, enforce transitions inside transactions and back invariants with constraints. Avoid generic repositories and implicit signal chains.

### Approved identity and access

Phase 2 configured AUTH_USER_MODEL = 'accounts.User' before migrations. The AbstractUser subclass in accounts/0001_initial has a UUID primary key, optional display_alias, inherited groups and permissions, and no username field. Seller and administrator credentials use normalized email and password. Email is unique case-insensitively when present. Multiple customers can have null email and unusable passwords. Keep phone identifiers in customers, outside the public user profile. Other apps must reference settings.AUTH_USER_MODEL with swappable dependencies.

Guests may browse public stores, products and comments and use public seller contact options. Registered customers will authenticate by verified phone OTP and can comment, inquire, follow or unfollow and manage per-store notification settings. Following and explicit marketing consent are independent. A display name can be requested before commenting. No customer phone is automatically disclosed to sellers. Customer OTP and SMS are simulated in local development. Email verification and JWT access are implemented.

### Phase 3 implementation

All eight apps share models, admin, views, urls, serializers, permissions, services, selectors, migrations and tests modules. Accounts, stores, catalog and subscriptions provide live endpoints. The frontend uses src/features/account.tsx, src/components/controls.tsx, src/lib/api.ts and semantic CSS variables mapped through Tailwind. Next.js proxies browser /api/v1 requests to Django. Guests enter directly through the marketplace.

User.email_verified_at is nullable. Existing administrator credentials remain valid. EmailAction stores the SHA-256 digest of a random, single-use verification or reset token, its user, email, purpose, expiry and consumption time. Password and alias are collected only after inbox verification. A pending account starts with an unusable password. Verified applicants receive the applicant group. The seller and customer groups are reserved for their respective workflows. The administrator group label alone grants no management privileges.

LoginSession stores a UUID, user FK, refresh digest, password-derived session stamp, absolute expiry and revocation time. PyJWT handles signed access and refresh tokens. An earlier valid refresh token with a mismatched digest revokes its session. A separate used-token table is unnecessary for this design. Authorization reads current database state. Django admin changes to inactive accounts revoke JWT sessions and email links. Status API changes are recorded in Django admin history.

### Phase 4 implementation and approved decisions

**Manual approval and one store per seller.** A verified applicant submits a name. Only one pending request may exist. A reviewer with stores.review_application can accept or reject another account’s request. The decision records reviewer, time and reason. Rejection requires feedback and permits a new submission. Approval locks the application and account, creates the unique owner’s store and changes group membership atomically. Store slugs are stable after renaming. Suspension hides the workspace without deleting data.

**One TZS price per product.** Size and color define unique options, each with its own availability. An empty size and color pair represents a standard option. Availability means at least one available option. Publishing requires an image and an option. Archiving is reversible. Deletion removes collection memberships and sets deleted_at. Published here means eligible for discovery queries. First publication and published product restocks create notification events.

**Access and media.** The dashboard at /seller uses the live account role. All seller endpoints require the seller group and resolve the active store from the authenticated user. Product and collection services lock the store during writes and constrain nested references. Django stores.Media holds store-owned uploads for profiles and products. Pillow decodes, reorients, resizes to at most 1600 pixels on either axis and re-encodes a metadata-free JPEG. Files live in backend/.private-media outside the public web root. The frontend fetches them with a bearer token and releases temporary object URLs. Keep the directory private and back it up with PostgreSQL. See the handover for orphan cleanup.

### Relational schema and future proposals


Core domain entities use UUIDs. Image and collection join rows and EmailAction use generated integer IDs. See migrations for actual timestamps and constraints. Arrows point to required foreign keys, ? denotes optional, U denotes a unique constraint. Store timestamps in UTC. Use Django's existing group and permission joins for many-to-many roles.

| Owner | Tables and relationships | Constraints and lifecycle |
| --- | --- | --- |
| accounts | User, EmailAction and LoginSession as implemented above | A single current refresh digest per session. |
| customers | Contact → User (one current per user), retired_at?, phone_ciphertext, phone_lookup (keyed digest, unique when verified), verified_at?. Challenge → Contact, purpose, code_hash, expires_at, attempts, consumed_at? | Normalize E.164 before lookup. Enforce uniqueness on verified numbers only, allowing pending challenges without reserving another person's number. Lock on verification, invalidate prior challenges and consent on change. |
| stores | Application → User, proposed_name, state, reviewer? → User, decided_at?. Store → owner User, name, slug U, description, cover? and logo? → Media, public_contact?, state | One pending application per user and initially one store per owner via unique owner. Approval creates store and grants seller group atomically. Suspend store independently of user. Public contact must be supplied explicitly for publication. |
| catalog | Category(name, slug U). Product → Store, → Category, title, description, price numeric(12,2), currency char(3), state, published_at?. Media (stores app) → Store, file U, alt. Image → Product, → Media, position. Variant → Product, size, color, available | Positive price, currency constrained to TZS, U(product, position), U(product, normalized size, normalized color) using empty values for absent options. Require at least a default variant and image to publish. Any available variant means available. No inventory reservations. |
| catalog | Collection → Store, name, slug. CollectionItem → Collection, → Product, position | U(store, slug), U(collection, product). Enforce same store on both sides in service and keep store immutable. |
| subscriptions | Follow → User, → Store | U(user, store). |
| engagement | Comment → User, → Product, body, state. Inquiry → sender User, → Product, body, state. Reply → Inquiry, → author User, body | Only visible comments and public aliases appear on product pages. Inquiry audience limited to sender and current authorized store owner. |
| notifications | ConsentEvent → Contact, purpose, channel, policy_version, action, occurred_at, source. Preference → Follow, purpose, enabled. Event → Product, kind, transition_id U. Delivery → Event, → Contact, channel, status, attempts, next_attempt_at, provider_ref? | Append-only grant/withdrawal history. U(follow, purpose), U(event, contact, channel) with channel stored on delivery. Default deny. Unfollow deletes preferences. Retain minimal suppression evidence per approved retention policy. |
| accounts | AuditEvent → actor User?, action, resource_type, resource_id, outcome, request_id | Restrict access and exclude contacts, message content, credentials and tokens. Record privileged changes and consent administration. |

Index public products by (store, state, published_at, id) and (state, published_at, id), comments by (product, state, created_at), follows by store, deliveries by (status, next_attempt_at). Start with ORM search and measure before adding search infrastructure. Support seller deletion via a deleted_at marker, separate from reversible archiving. Exclude deleted products from public and ordinary seller queries and suppress pending sends. Confirm permanent purge rules for referenced products. Cascade disposable joins. Define erasure and retention before collecting real data.

### Authorization and delivery

- Guests read active stores and published products of active owners. Signed-in active users may also manage their own follows, contacts, preferences and engagement. Seller adds rights in the owned active store only. Groups may overlap.
- Use named permissions for application review, suspension and moderation. Staff status alone grants no API override. Never grant roles or accept owner IDs through ordinary profile or product writes. Recheck current user, session, permissions and store state on each request, including media and nested relations.
- Record first publication or unavailable-to-available transitions under a product lock in the same transaction as Event. A worker claims committed jobs, deduplicates recipients and rechecks active status, verified contact, latest explicit grant, follow, preference and current visibility immediately before dispatch. Cancel pending sends on revocation. Reuse delivery ID as provider idempotency key, reconcile uncertain outcomes before retry, cap retries and inspect failures. No seller exports of recipients.
- Proposed audience is followers who explicitly enable each alert type. Use selected sellers as the scope. Marketplace-wide alerts would require separate approval. Following alone never implies consent.

## Frontend and reference review

Scope covers all three static PNGs, the design brief, agent guidance and starter App Router files. No marketplace screens exist to exercise. The findings concern copying the references literally.

| Severity | Domain | Location | Before | Proposed change | Why |
| --- | --- | --- | --- | --- | --- |
| High | Accessibility and consent | [Onboarding](design/customer-onboarding.png), phone panel | +1, checked box below Continue, no visible skip | Label the +255 field, put unchecked consent above Continue and show Skip for now | Prevent accidental enrollment and preserve guest access |
| High | Writing | Onboarding privacy line | Absolute promise of no third-party sharing | Describe verified data handling after provider selection | A delivery provider may need the number |
| High | UI | [Discovery](design/marketplace-discovery.png), header and cards | Cart, stars and rating filters | Phase 5.2 allows filters using recorded ratings. Omit carts and defer favorites and verification badges | Avoid implying unsupported capabilities or trust claims |

**Coverage and verification** — Compared the three images against the brief. Layout, typography, colors and UI treatments below are visual observations and proposed values. Accessibility and writing conflicts appear above. Motion, keyboard interaction, responsive states, rendered contrast and loading/error behavior remain unverified until implementation. **Verdict — Block direct reproduction** until the listed conflicts are resolved.

### Composition and responsive behavior

- Onboarding pairs a large editorial photograph with a bold two-tone headline, lavender form panel, privacy copy and category tiles. Stack on narrow screens, keep the form and skip visible before decorative imagery. Explain arrivals and restocks separately from verification.
- Discovery uses a white navigation bar, wide search, pale photographic banner, category pills, filter rail, results count and sorting. Use three seller columns on wide screens, two on tablet and one on phones. Keep the cover, overlapping avatar, short description, tags, Follow and View store. Offer latest products and Become a seller alongside seller discovery.
- [Store profile](design/seller-store-profile.png) illustrates navigation from compact seller cards to a separate storefront. Use a cover, inset identity panel, follower count, follow toggle, contact section, collection navigation and store-scoped search. Product cards show consistent image frames, text status badges, title, formatted price and comment count. Move from four columns to two, then one when content needs it. Keep search and filter triggers visible as the rail becomes a dialog.
- Product detail places a gallery beside price, variants, availability and contact options, then comments and private inquiries. Stack in reading order on phones. Seller and admin pages reuse the same controls with task navigation and responsive lists.

### Source organization and tokens

Keep frontend/src/app for layouts, loading, error and route boundaries. Group public discovery, sellers/[slug] and products/[id] separately from account, seller and administration. Use src/features for domain forms and queries, components/ui for primitives, components/marketplace for shared cards, and lib/api for typed transport, error mapping and session refresh. Default to Server Components for public content. Isolate interactive filters, dialogs, follow state and forms in client components. Persist shareable filters in URLs. Refresh public data after publication or suspension and never cache private responses in shared Next.js output.

Map CSS variables in globals.css through Tailwind @theme inline. Proposed light theme starts with the brief's action #7C3AED, hover #5B21B6, tint #EDE9FE, canvas #F8F7FC, surface #FFFFFF, ink #1F2937, muted #6B7280, divider #E5E7EB, success #16A34A and danger #DC2626. Use darker text on pale status fills and a separate strong input edge. Test each pairing before release. Keep dark appearance pending a complete palette.

Use the existing Geist sans family consistently, bold 32–48px display, 20–24px sections, 16px body and inputs, 14px metadata, expressed in rem. Body line-height 1.5. Use tabular prices, a 4px spacing unit, 8px within groups, 16–24px between, 16px mobile gutters, 12px controls, 16px cards, pill chips and soft elevation. Align grids to shared edges. Use one outline icon set with accessible names.

Share Button, Field, PhoneField, ConsentField, Dialog, Toast, Skeleton, SearchBar, FilterPanel, SellerCard, ProductCard, FollowButton and AvailabilityBadge. Provide keyboard focus, dialog focus return, 44px touch targets, inline recovery, announced feedback, empty results with Clear filters and confirmation for destructive actions. Limit small transitions to 150ms and respect reduced motion. Test at 320px, tablet, desktop, 200% zoom and with long translated labels. Target 4.5:1 normal text and 3:1 meaningful control boundaries.

