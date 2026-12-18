# StyleMarket phase handovers

## Phase 7 — Customer accounts and simulated SMS

17 December 2026 · Ready to test locally. Both migrations are applied. A random CONTACT_SECRET was added to backend/.env. Keep it private and stable. The original demo customer's email login still works with a simulated contact. No SMS subscription, email service or new password is required.

### Test a customer account

1. Use a private browser window. Open [Customer sign-in](http://localhost:3000/customer) or choose the customer link on [Login](http://localhost:3000/login). Skip for now goes to the marketplace without creating a customer.
2. Use a **test number only**, for example 712 345 678 after +255. Request a code and open the exact text file shown on the screen under backend/.local-sms/. Enter its six digits, including leading zeros. A code lasts five minutes, works once and allows five attempts. Requesting a replacement invalidates the previous code. Limit five requests per number in ten minutes.
3. You arrive at [Following](http://localhost:3000/following). Follow a store through [Sellers](http://localhost:3000/sellers). Choose Follow & allow SMS alerts, then open Account → Notifications. Check both types for this seller and disable one. Account → Settings & privacy also links to Notifications and phone changes. Refresh to verify the choices. Sign out from Account and use the same number and a fresh code to return.
4. To change the number, use Change mobile number under preferences. Verify a different unused test number. Your follows remain, old sessions end and alerts reset. The old number no longer signs into that account.

### Test alert delivery

1. In another browser profile, sign in as the selected seller. Publish a new test product for arrivals. For restocks, make every option unavailable on a published product, then make one available. A second available option does not trigger another restock.
2. From backend with the virtual environment active, run `python manage.py deliver_alerts`. Each invocation processes up to 250 due deliveries and prints aggregate counts. Open the new `backend/.local-sms/alert-<id>.txt`. Re-run to check for duplicates. No scheduled service runs automatically. Failed writes retry after one and two minutes on subsequent runs, then stop.
3. Open the unsubscribe URL from the file in a signed-out window and confirm. Only that alert type stops across stores. Try another event and unfollow or withdraw before running the worker. No new message should be written. Re-following requires selecting the store again.
4. Keep the local folder private. Files include codes and unsubscribe links. They are ignored by Git and remain on disk until removed. Never use real numbers in the simulator.

### Another checkout

Install backend/requirements.txt in the existing virtual environment. In backend/.env use DJANGO_DEBUG=true and ENABLE_DEMO_DATA=true only for local development. Generate a unique CONTACT_SECRET once with `python -c "import secrets; print(secrets.token_hex(32))"` and store its output after CONTACT_SECRET=. Replacing this key breaks lookup and decryption. Restart Django after editing the file. Run `python manage.py migrate`, then `python manage.py seed_demo --customer` if using the demo customer. Start both servers as usual. Run `python check_foundation.py` for the isolated PostgreSQL tests.

Live delivery is disabled. Provider selection, recovery, retention, languages and production consent wording remain open.

## Phase 6.1 administration refinements

The local migrations are applied. The existing demo admin has category and history access. No new environment variables, credentials or email service are needed. Other development checkouts can follow the setup commands below. Running seed_demo --phase6 synchronizes passwords with local values, including any demo password changed through Settings.

### Test the admin refinements

Sign in with the [demo administrator](#phase-6-local-test-accounts) and open [Administration](http://localhost:3000/administration).

1. On Overview, select 7, 14 or 30 days and switch between new comments, inquiries and stores. The chart uses UTC days. The overview totals remain independent of the chart period.
2. In [Categories](http://localhost:3000/administration?section=categories) create a temporary unused category, rename it and delete it. Its slug stays stable on rename. Delete is unavailable for categories linked to products, including archived and soft-deleted listings.
3. Search Users by display name, ID prefix or store name. Try UrbanWear. Select View profile to see account status, join date, engagement counts and any associated store. Private customer contacts and message bodies stay out of this view. Search Stores by location or name and Products by title, category or store.
4. Open [History](http://localhost:3000/administration?section=history) and search for category or the administrator name. Check the new actions and timestamps. Earlier application decisions may predate logging.
5. Open Settings from the account dropdown. Check the location and rating filter switches independently on Sellers. Restore your preferred settings. Edit your display name if desired. Password changes require the current password and sign out all sessions.
6. Send an inquiry from the customer demo account. Open [Inquiries](http://localhost:3000/inquiries) as the seller. Check the Unread marker before selecting the thread. Open it, refresh and verify the marker clears. Reply and repeat as the customer. Refresh manually to check for new messages.

**Deferred by owner decision** — Seller verification badges remain hidden and customer reviews cannot be submitted. Formal policies are required before either is activated. The rating filter works with existing recorded scores.

## Phase 6 engagement and administration

**Ready for local review.** The two migrations are applied and the demo staff account has the new permissions. Keep Django and Next.js running. No new secrets, mail service or verification links are required. The demo admin uses the [StyleMarket dashboard](http://localhost:3000/administration). The Django admin at port 8000 is separate.

### Test administrator navigation

Open [Administration](http://localhost:3000/administration) as the demo administrator. Choose Products and scroll the right pane. The top bar, sidebar and breadcrumb stay visible while the content below the breadcrumb scrolls. Select Applications to review sellers without leaving the dashboard. Refresh to keep the selected section. At widths up to 800px, open the menu from the top bar and choose a section or press Escape to close it. Select the top-right administrator icon to open Settings or Log out. Escape or a click outside the menu dismisses it. Log out returns to sign-in. The breadcrumb above the page title shows the current section. Select Administration to return to Overview. In Categories, choose Delete on an unused category to check the red confirmation button. Cancel to preserve the category. Successful actions show a green message for five seconds. No environment or database changes are required for this layout.

### Test the full flow

Use separate browser profiles for each role. Two tabs in one browser normally share a session.

1. **Customer** — [Sign in](http://localhost:3000/login) with customer@stylemarket.test and the original DEMO_SELLER_PASSWORD from backend/.env. Find an UrbanWear TZ product through [Sellers](http://localhost:3000/sellers). Submit a public comment. It stays pending until an administrator approves it. Send a separate private question using Ask the seller.
2. **Seller** — Sign in as seller1@stylemarket.test and open [Inquiries](http://localhost:3000/inquiries). Reply to the question. Back in the customer profile select Refresh inbox. The seller2 account cannot open the UrbanWear TZ conversation. The admin sees a count only.
3. **Administrator** — Sign in as admin@stylemarket.test. Under [Administration](http://localhost:3000/administration) open Comments, choose Pending, approve a comment and give a reason. Reload the product as a guest. Only approved comments appear. Another verified customer can report a visible comment. The seeded customer cannot report their own comment.
4. In Products hide a demo item with a reason. Verify its public page is unavailable. Release the hold to restore its previous publication state. In Stores suspend and reactivate a demo store. In Users deactivate and reactivate a demo account. This revokes its sessions, so sign in again. Restore demo states after testing.
5. Under Settings turn the rating filter off and refresh Sellers. Turn it on again. Applications opens the review queue. Manage categories through Categories in the dashboard.

### Another development checkout

With the local demo flags and passwords configured, run these from backend. The final test command uses a separate schema and rolls it back.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo --catalog --customer
.\.venv\Scripts\python.exe manage.py seed_demo --phase6
.\.venv\Scripts\python.exe check_foundation.py
```

Inbox refresh is manual. The demo logins are for local use only. Retention policy, production throttling and phone verification remain open before real customer use.

## Phase 6 local test accounts

Use [Sign in](http://localhost:3000/login) in separate browser profiles. These accounts are preverified and need no email provider. The local passwords below are referenced by their private backend/.env variable names. These override older shared password instructions for the first two demo sellers.

| Login | Password variable | Expected access |
| --- | --- | --- |
| seller1@stylemarket.test | DEMO_SELLER1_PASSWORD | UrbanWear TZ |
| seller2@stylemarket.test | DEMO_SELLER2_PASSWORD | Classic Pants |
| customer@stylemarket.test | DEMO_SELLER_PASSWORD at creation | Comments and private inquiries |
| admin@stylemarket.test | DEMO_ADMIN_PASSWORD | Administration dashboard, review seller applications and access the limited [Django admin](http://127.0.0.1:8000/admin/) |

The personal superuser and other demo accounts are unchanged. To change these three passwords, edit the corresponding local variables and run `.\.venv\Scripts\python.exe manage.py seed_demo --phase6` from backend. Changed credentials revoke existing sessions. On a fresh local database, run migrations and seed the demo catalog first. Requires DEBUG, demo data opt-in and a loopback database. Keep these credentials confined to local development.

## Windows development server startup

If Windows Application Control blocks `psycopg_binary._psycopg`, use the two optional settings at the end of backend/.env.example in backend/.env. Set `PSYCOPG_IMPL=python` and point `POSTGRES_BIN` to the installed PostgreSQL bin folder containing libpq.dll. This machine uses `C:/Program Files/PostgreSQL/18/bin`. Restart Django after changing these settings. From backend run `.\.venv\Scripts\python.exe manage.py runserver` and open [the stores API](http://127.0.0.1:8000/api/v1/stores/).

Read the newest entry first for setup steps, local testing and known issues. See the [roadmap](ROADMAP.md) for phase status and upcoming work.

## Phase 5.2 seller discovery

Open [Sellers](http://localhost:3000/sellers). No new environment variables are needed. The local stores.0003 migration was applied. On another checkout run `.\.venv\Scripts\python.exe manage.py migrate` from backend.

1. In the [seller dashboard](http://localhost:3000/seller), choose Store profile then Edit store. Select audiences, enter comma-separated brands and a public location, and save. These optional fields start empty.
2. In a private window, search for that store, brand or a published product. Select Women, Men or Kids. Sellers clears the audience choice.
3. Try category and location filters together. On mobile open Filters first. Change Most relevant to Newest or Name A–Z. Copy the URL to a new tab and compare results. Clear all resets the directory.
4. All ratings includes unrated sellers. Minimum ratings exclude them, so zero matches are possible. No scores were seeded. Authorized staff can record genuine customer feedback under Store ratings in Django admin. Public rating submission and an admin switch for filter visibility are deferred.

## Storefront navigation update

No database or environment changes. Open [Sellers](http://localhost:3000/sellers) and choose a store.

1. Products opens by default. Choose a category and availability, then press **Filter**. Search works separately and keeps applied filters. Reset clears the search and filters.
2. **About Seller** shows store information. Return to **Products** to resume browsing.
3. **Collections** appears when a collection has published products. Open it to see the first collection. Select a named subtab to switch collections. Each has its own URL. Switching collections clears filters so you see its full contents. Products returns to the store catalog.
4. Confirm the homepage still offers sorting and the full set of filters.

## Phase 5.1 — Storefront refinement

The optional store fields migration has been applied locally. No .env changes are needed. On another checkout run `.\.venv\Scripts\python.exe manage.py migrate` from backend.

### Test the storefront

1. Sign in as a seller and open [Store profile](http://localhost:3000/seller). Choose **Store profile** then **Edit store**. Enter a specialty such as Men's fashion and a public location such as Dar es Salaam, TZ. Both are optional. Avoid private addresses. Save and reopen the editor to check persistence.
2. In a private window, open [Sellers](http://localhost:3000/sellers) and choose **View store**. Check the logo, cover, name, specialty, location, description and totals. Existing profiles start with the two new fields blank.
3. Filter by category. Open **About Seller** for the full description and contact, then return to **Products**. The selection should persist. Check green Available and red Sold out labels on listings with different stock states.
4. Use the [demo customer](#test-following) to follow a seller. Press **Following** to unfollow. Check the follower total and five-second notice. On phones the controls move below the store description.
5. Clear the optional fields to remove them from the profile. Verification badges, alerts and Updates are deferred.

## Phase 5 — Public marketplace

**Local setup is complete.** No new environment variables, passwords, API keys or email setup are needed. The subscriptions migration added the follow table. Existing accounts and catalog edits were preserved. Keep Django running at http://127.0.0.1:8000 and Next.js at http://localhost:3000.

### Try the marketplace

1. Open [Home](http://localhost:3000/) in a private window. Expect latest products without signing in. Drafts and archived listings stay private. Sold-out listings remain visible.
2. Choose a category or search by product or store name. Select a sort order and choose **Search**. Open **Filters**, enter a size, color or TZS range and choose **Apply filters**. Copy the resulting URL to a second tab. Expect the same results. Reset clears the filters. Pagination appears above 24 matches.
3. Open a product, select size and color combinations and check stock. All options share the same TZS price. Select the seller name to see the storefront. Choose a collection to see published products in seller order. Only the public contact appears. A missing contact is labeled.
4. Browse [Sellers](http://localhost:3000/sellers) on desktop and mobile. Guests see a sign-in link for following. Seller registration is available at [Become a seller](http://localhost:3000/register). The [dashboard](http://localhost:3000/seller) is unchanged.

### Test following

Use a separate browser profile or sign out of the seller account. At [Sign in](http://localhost:3000/login), use **customer@stylemarket.test** with the value of DEMO_SELLER_PASSWORD in your private backend/.env at the time the customer was created. Open [Sellers](http://localhost:3000/sellers), choose **+ Follow**, then visit [Following](http://localhost:3000/following). Refresh to check persistence. Choose **Unfollow** to remove the store. Success messages close after five seconds.

This customer is preverified for development. Sellers and guests cannot follow with their current roles. Public phone registration, OTP and alert preferences remain pending. Following sends no messages and grants no marketing consent.

For another configured local checkout, run these commands from backend with the existing demo settings enabled. Seeding leaves existing passwords unchanged.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo --catalog --customer
.\.venv\Scripts\python.exe check_foundation.py
```

## Phase 4 — Seller dashboard and catalog

17 December 2026 · **Ready for local testing.** Your administrator and all existing accounts were preserved. The database now has three demo stores, eight categories, nine products and three collections. Each demo store starts with two published listings and one draft.

### Open the dashboard

1. Open [Sign in](http://localhost:3000/login) and use `seller1@stylemarket.test` with DEMO_SELLER_PASSWORD from your private backend/.env. If you already signed in, refresh the tab.
2. Choose **Open seller dashboard** or go directly to [the seller workspace](http://localhost:3000/seller). Expect UrbanWear TZ, three products and a New arrivals collection.
3. Select Account to return to the account screen and sign out. Try seller2@stylemarket.test for Classic Pants and seller3@stylemarket.test for ShoeZone. Each sees only their store. Use separate browser profiles to compare sessions.

No new environment values are needed. Pillow 12.3.0 is installed. Migrations stores.0001_initial, catalog.0001_initial and catalog.0002_categories are already applied. Your uploads live in the ignored backend/.private-media folder. Do not expose this directory through a static file server.

### Start locally

If the servers are stopped, use two PowerShell windows at D:\Projects\StyleMarket. If a server already occupies a port, use the running instance. Restart the existing server after dependency changes.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000
```

```powershell
Set-Location frontend
npm.cmd run dev
```

### Test products and store management

Dashboard success messages disappear after five seconds. Select Dismiss to close one sooner. Saving another change starts a fresh five seconds. Validation errors stay visible for correction.

A collection groups products from your store by theme, such as New arrivals or Office wear. Check only the products you want to include, in display order. You can save an empty collection and add items later. Removing a product from a collection leaves it in your catalog. Changing stock does not change membership.

1. Select Add product. Give a disposable listing a name, choose a category, enter a positive TZS price and save the draft. Publish without a photo to verify that the server requests one.
2. Edit the draft and add two photos. Use JPG, PNG or WebP up to 5 MiB and 16 megapixels. You can use backend/catalog/demo/0.jpg and 1.jpg. Select Set first to choose the cover.
3. Enter two different size and color combinations. Leave one available. Save and publish. Confirm the Published and Available labels. Toggle every option off and save. Confirm Sold out. All options share one price.
4. Use search, category, status, availability and sorting. Create a collection under Collections. Select products in order and save. Reopen the collection to check membership.
5. Under Store profile, edit the name, description, public business contact, logo and cover. Refresh to verify persistence. Only enter contact information intended for a public storefront.
6. Archive the disposable listing, publish it again and confirm Delete. The listing disappears from the catalog and its collections. This is a soft deletion. The seller cannot restore it from the dashboard.

### Test manual approval

1. In a separate profile, sign in as pending@stylemarket.test with the same demo password. Choose Apply for a store, enter a name and submit. The applicant should see a pending status.
2. As your administrator, sign in through the Next.js login page and choose Review seller applications. Alternatively open [Django admin applications](http://127.0.0.1:8000/admin/stores/application/), select a row and run the approval or rejection action. Django admin and Next.js have separate sessions.
3. To test rejection first, enter a reason in the Next.js reviewer and reject. Have the applicant refresh, read the feedback and resubmit a revised name.
4. Approve the request. Refresh the applicant’s dashboard. One empty store is created and the account is promoted to seller. **This changes the demo applicant permanently.** To keep the pending fixture untouched, use a new verified applicant instead. The isolated tests already cover both decisions.
5. Optional suspension test on a disposable store only. In Django admin → Stores → Stores, clear Active and save. Dashboard requests should fail after refresh. Re-enable the store afterward. Manage categories under Catalog → Categories.

### Repeat validation and maintenance

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py check
.\backend\.venv\Scripts\python.exe backend/manage.py makemigrations --check --dry-run
.\backend\.venv\Scripts\python.exe backend/manage.py migrate --plan
.\backend\.venv\Scripts\python.exe backend/check_foundation.py
.\backend\.venv\Scripts\python.exe backend/manage.py prune_media
Push-Location frontend
npm.cmd run lint
.\node_modules\.bin\tsc.cmd --noEmit --incremental false
npm.cmd run build
Pop-Location
```

For a fresh local environment only, after configuring the Phase 3 secrets and installing backend/requirements.txt, apply migrations and run the following with the Phase 3.1 local demo flags. Repeating this command only creates missing demo stores, leaving existing catalogs as edited.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py seed_demo --catalog
```

The prune_media command reports unused uploads over 24 hours old. Review its count before explicitly adding --apply to delete those files. Linked photos remain protected. No scheduled deletion is configured.

**Verified** — 36 backend tests passed in an isolated PostgreSQL schema. Tests include approval, reapplication, permissions, cross-store reads and writes, invalid photos, suspension, price and variant validation, collection membership, repeat seeding and cleanup. No migrations pending. Frontend lint, type check and production build passed. Edge exercised a real demo seller, photo upload, draft creation, publish, stock change, archive and deletion, and opened the profile and collection editors. The test listing and upload were removed. The application review path was tested through Django API tests. Administrator credentials were never needed for browser testing.

**Scope** — Published products are ready for Phase 5 public discovery. Public storefronts, customer-facing feeds and notifications are not live yet.

---

## Phase 3.1 — Local demo accounts (historical)

17 December 2026 · **Ready to use on this computer.** All four accounts are active and email-verified. The existing administrator and normal registration flow are unchanged. No message was sent. No Resend key, migration or verification link is needed.

### Sign in

1. Open `backend/.env` privately. Copy the value after `DEMO_SELLER_PASSWORD=`. All four demo accounts initially share this randomly generated password. Keep it out of chat, screenshots, Git and production.
2. Open [Seller sign-in](http://localhost:3000/login) in a private window. If the site is stopped, use the two [startup commands](#setup-on-this-computer) below.
3. Sign in with one address below and the demo password. Check the display name and role. Reload to verify session restoration. Sign out before switching accounts, or use separate browser profiles.

| Login email | Display name | Expected role |
| --- | --- | --- |
| seller1@stylemarket.test | UrbanWear TZ | seller |
| seller2@stylemarket.test | Classic Pants | seller |
| seller3@stylemarket.test | ShoeZone | seller |
| pending@stylemarket.test | Pending Seller | applicant |

The applicant is pending seller approval, not email verification. It should display “Email verified · Seller applicant”. None of these users can enter Django admin. Try a wrong password to confirm sign-in is denied. Store records, products and the dashboard are now available in Phase 4. Customer OTP is planned for Phase 7.

### Recreate missing accounts on a development machine

The current database has already been seeded. For a fresh migrated local database, set DJANGO_DEBUG=true, ENABLE_DEMO_DATA=true and DEMO_SELLER_PASSWORD to a unique strong password in backend/.env. The example file defaults to disabled. Run from the project root in PowerShell.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py seed_demo
.\backend\.venv\Scripts\python.exe backend/check_foundation.py
```

The command requires a loopback database host and both flags. On this machine the first run created four users and the second created zero. Repeats preserve password changes, role changes and deactivation. Changing the environment password only affects newly created accounts. Use Django admin to reset an existing demo password if needed. A conflicting unrelated account aborts the entire run.

Set ENABLE_DEMO_DATA=false to block future seeding. Existing accounts remain usable until deactivated under Django admin → Accounts → Users. Never copy demo users or their credentials to production.

**Verification** — All four local sign-ins and role checks passed. Existing users were unchanged. All 27 isolated tests passed, including the API login, no-email, production guard and conflict rollback checks. Django reported no system issues or model drift.

## Phase 3 — Account access and UI foundation

17 December 2026 · Ready for local testing. Your existing administrator and database credentials were preserved. **Do not repeat Phase 2 setup.**

### Delivered

- Standardized the eight Django app packages. The account domain has working logic and tests. The other domains have file scaffolds.
- Added email registration, verification, password changes and resets, access JWTs, rotating refresh sessions, logout and administrator-controlled account status. Django admin remains separate.
- Added the responsive Next.js seller portal, reusable fields, semantic styling, role display, guest entry and typed API client. Guests see a preview until discovery is delivered in Phase 5. Email verification makes a seller applicant. Store approval and seller management arrive in Phase 4. Customer phone OTP remains scheduled for Phase 7.

### Setup on this computer

No new values to enter. A private JWT_SIGNING_KEY was generated in backend/.env. Keep it unchanged and separate from DJANGO_SECRET_KEY. PyJWT was installed in the existing environment. Migrations accounts.0002_access and accounts.0003_roles are applied. No SQLite or Git history changes.

Open [StyleMarket](http://localhost:3000/) and [Django admin](http://127.0.0.1:8000/admin/). If the servers are stopped, start them from D:\Projects\StyleMarket in separate PowerShell windows. Only run one frontend server on port 3000.

**Terminal 1**

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000
```

**Terminal 2**

```powershell
Set-Location frontend
npm.cmd run dev
```

Use localhost consistently when following email links so browser cookies stay on the same host. If port 3000 is busy, try opening the running site first. A Next.js build needs network access for the Geist font. Stop terminal servers with Ctrl+C.

### Login and optional Resend delivery

Use [Sign in](http://localhost:3000/login) or the home page. Both serve the login form before checking for a session. Keep only one Next.js server on port 3000. If an old tab still shows a placeholder, hard-refresh with Ctrl+F5.

For real verification and reset emails, [verify a domain in Resend](https://resend.com/domains) and [create a sending key](https://resend.com/api-keys). Edit the existing lines in the private backend/.env, replacing the example key and sender. Do not put these secrets in frontend files.

```dotenv
EMAIL_DELIVERY=resend
RESEND_API_KEY=re_replace_with_your_key
DEFAULT_FROM_EMAIL="StyleMarket <accounts@your-verified-domain.com>"
FRONTEND_ORIGIN=http://localhost:3000
```

Restart Django after editing. Keep DJANGO_DEBUG=true locally. The Resend mode sets smtp.resend.com, port 587, STARTTLS and username resend automatically. The key is the SMTP password. See the [Resend SMTP guide](https://resend.com/docs/send-with-smtp). For links opened from other devices, use a reachable HTTPS frontend origin instead of localhost. Disable link tracking on authentication emails.

To test real delivery after opting in, use an address you control, request registration once and check your inbox and Resend dashboard. The application returns a generic response even for an existing address or an SMTP failure. Check the Django terminal for delivery errors. Set EMAIL_DELIVERY=file and restart to return to private local previews. The setup was tested with simulated SMTP failure and settings checks only. No real Resend message was sent.

### Test the feature

1. Open a private browser window at http://localhost:3000/. Choose Continue as guest, then Become a seller. Enter an unused test address such as boutique-demo@example.invalid. Choose Send verification link.
2. **Default local delivery.** Django writes messages to the ignored folder `backend/.local-mail/` while EMAIL_DELIVERY=file. Open the newest .log file for your address in a text editor. Copy the complete line beginning `http://localhost:3000/#verify=` into the browser. Keep links private. They expire after 30 minutes. No external email is sent.
3. Enter a display name and strong password, then verify. Sign in with that email and password. Expect your name and Seller applicant status. Refresh the tab to confirm the session persists. No store rights are granted.
4. Choose Change password. Try a short password first and expect a validation error. Use a strong new password. Expect sign-out on all devices. Confirm the old password fails and the new one works.
5. Sign out and select Forgot password? Request a reset for the test account. Open the newest matching local message and follow the `#reset=` link. Set a new password. Reusing the link must fail on submission.
6. In a separate administrator window, open Accounts → Users in Django admin. Uncheck Active for the disposable applicant and save. Refresh the applicant tab and retry signing in. Access should be denied. Re-enable the applicant if needed. Do not deactivate your own administrator.
7. Sign out. Remove only your disposable test account through Django admin if desired. Keep test mail private and delete the corresponding local test messages after use.

If a message is missing, check the address, expiry, local backend terminal and latest files. Already registered accounts should use password reset. Responses intentionally avoid confirming registered addresses. If throttled, wait a minute. For server errors restart Django after checking backend/.env. Do not share the file.

### Repeat checks and known limits

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py check
.\backend\.venv\Scripts\python.exe backend/manage.py makemigrations --check --dry-run
.\backend\.venv\Scripts\python.exe backend/manage.py migrate --plan
.\backend\.venv\Scripts\python.exe backend/check_foundation.py
Push-Location frontend
npm.cmd run lint
.\node_modules\.bin\tsc.cmd --noEmit --incremental false
npm.cmd run build
Pop-Location
```

Stop the frontend before rebuilding. Observed zero Django issues, no model drift or pending migrations, 19 passing tests with schema rollback, and passing lint, type check and production build. Expected 400, 401 and 403 responses appear during negative tests. An isolated Edge session exercised guest navigation, registration, local email verification, login, reload and logout. Its test account and email were removed.

For a **fresh checkout only**, use the Phase 2 database instructions with the updated backend/.env.example. Generate both keys independently using `.\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"` twice and put one output in each private key field. Install backend/requirements.txt, apply migrations to the intended database and run npm.cmd ci in frontend.

Production delivery, HTTPS, shared rate limiting, trusted proxy configuration, expired-session cleanup and full accessibility testing remain release tasks. For deployment use DJANGO_DEBUG=false, HTTPS FRONTEND_ORIGIN, DEFAULT_FROM_EMAIL and EMAIL_DELIVERY=resend with RESEND_API_KEY. For another SMTP provider use EMAIL_DELIVERY=smtp and configure EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER and EMAIL_HOST_PASSWORD. The Next.js server can use DJANGO_ORIGIN for the Django upstream at build time. Never publish private keys or email credentials.

---

## Phase 2 — Foundation complete (historical)

16 December 2026 · The initial migrations have been applied. **Your next step is to create your own local administrator.**

### Delivered and verified

Django uses PostgreSQL, DRF and eight registered apps. The accounts app provides a UUID user, case-insensitive email login, passwordless account support and Django admin integration. The seven remaining apps are scaffolds. JWT, seller registration pages, SMS verification, customer registration and the marketplace dashboard are future work.

PostgreSQL database and owner were both verified as stylemarket. The database was empty before migration. All 19 migrations applied, 10 tables were created, accounts_user exists and auth_user does not. There were zero permanent users at verification. Your existing backend/.env works. Leave it unchanged. No new credentials, frontend variables or database permissions are required.

### Create your administrator and sign in

Open PowerShell in D:\Projects\StyleMarket. Run this once and enter your own email and a new private password twice. Password input stays invisible. Use a password distinct from the PostgreSQL role password.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py createsuperuser
```

Expect "Superuser created successfully." If your email already exists, check whether you already created the administrator. Start the local server in the same window.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000
```

1. Open [Django admin](http://127.0.0.1:8000/admin/). Use your administrator email and password. No frontend server is needed.
2. Under Accounts, open Users. Confirm your email and staff status. Open your user to see the UUID. Leave permissions unchanged.
3. Log out. Revisit /admin/ and confirm you must sign in again. An incorrect password should keep you on the login screen.
4. Stop the server with Ctrl+C. Keep your administrator for future local work.

### Repeat the checks

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py check
.\backend\.venv\Scripts\python.exe backend/manage.py makemigrations --check --dry-run
.\backend\.venv\Scripts\python.exe backend/manage.py migrate --plan
.\backend\.venv\Scripts\python.exe backend/check_foundation.py
```

Expected and observed results were zero system issues, no model changes, no pending operations and nine passing tests. Django's test client received HTTP 200 at /admin/login/. Tests covered temporary admin sign-in, access denial, deactivation, email uniqueness and passwordless users. The foundation script uses a temporary PostgreSQL schema with transaction rollback because the development role cannot create databases. Use it only for this local foundation suite. No temporary accounts remain.

Earlier Phase 2 checks passed for pip, lint, TypeScript and the Next.js build. Local debug settings still produce five deployment warnings. Personal browser login awaits your administrator creation. Next up is [Phase 3](ROADMAP.md#proposed-delivery-order).

### Environment reference for a fresh checkout only

1. Open **backend/.env** locally. It already exists on this machine with a generated DJANGO_SECRET_KEY. Keep that key private. No frontend environment file is needed. Process environment values take precedence over the file.
2. Use an existing dedicated local development database and non-superuser role if available. Otherwise in pgAdmin connect to your local PostgreSQL 18 server as an administrator. Under Login/Group Roles create a role named `stylemarket`, set a new password under Definition and enable Can login under Privileges. Leave superuser disabled. Under Databases create a database named `stylemarket` owned by that role. Skip any creation step for an existing object. Do not reuse a database containing unrelated data.
3. Keep DB_HOST=127.0.0.1 and DB_PORT=5432 for this local server. Set DB_NAME and DB_USER to the actual database and login role (both default to stylemarket). Enter the role's password after DB_PASSWORD= in the local file. Quote values containing spaces or #. Save and restart any running Django process. Never send the password in chat or commit it.
4. Keep DJANGO_DEBUG=true for local use only. Keep DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1]. No production URL is required.

On a different checkout with an existing backend virtual environment, install dependencies and initialize the file **only if absent**. Run from the project root in PowerShell. Then follow steps 2–4 above.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (!(Test-Path backend/.env)) {
    .\backend\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; Path('backend/.env').open('x', encoding='utf8').write(Path('backend/.env.example').read_text().replace('DJANGO_SECRET_KEY=', 'DJANGO_SECRET_KEY='+secrets.token_urlsafe(64)))"
}
```

### Verify the database without migrations

From the project root after saving the credentials, run this read-only check.

```powershell
.\backend\.venv\Scripts\python.exe backend/manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('Connected to PostgreSQL. Visible table count:', len(connection.introspection.table_names()))"
```

A new, dedicated database should have zero tables before the first migration. On a fresh checkout, after confirming the target is empty, run `.\backend\.venv\Scripts\python.exe backend/manage.py migrate`. The current development database is already migrated.

---

## Phase 1 — Inspection and planning (historical)

16 December 2026 · Awaiting architecture and custom user approval

**Delivered** — [Architecture and schema](ARCHITECTURE.md), [API proposals](API.md) and the [implementation roadmap](ROADMAP.md). No marketplace features, new endpoints, database tables or setup files were created.

**Your next action** — Review the [decisions for review](ROADMAP.md#decisions-for-review), especially the proposed username login, separate verified phone contact and custom user model. Approve the architecture and identity strategy before implementation or migrations.

**Local settings** — No credentials or URLs are needed for this phase. Django still uses SQLite. There is no configured project .env loader yet. Proposed Phase 2 locations are backend/.env for private database settings and frontend/.env.local for frontend settings if needed. Wait for the verified templates and variable names. Keep passwords, secret keys and credential-bearing URLs out of frontend settings, Git, chat and screenshots.

**Repeat the baseline checks** — Run in PowerShell from the project root with the existing installations. These commands do not apply migrations.

```powershell
.\backend\.venv\Scripts\python.exe backend\manage.py check
Push-Location frontend
try {
    .\node_modules\.bin\tsc.cmd --noEmit --incremental false
    npm.cmd run lint
} finally {
    Pop-Location
}
```

**Expected results** — Django reports no issues. TypeScript exits successfully without diagnostics. Lint currently reports two errors in scripts/next.cjs and one warning in postcss.config.mjs. See [checks performed](ROADMAP.md#checks-performed) for details. These checks do not verify PostgreSQL connectivity. No marketplace flow is available to click through yet.

## What to record after each future phase

Add the newest dated handover first. Keep prior entries for history and mark superseded setup instructions. Update the phase status in [ROADMAP.md](ROADMAP.md) and include the following even when a section has no changes.

1. **Delivered** — List working features, changed pages and endpoints, and deferred items. Link to the relevant contracts.
2. **Your setup** — Give exact file paths, template copy commands for first setup, and keys to add for existing installations without overwriting local values. Explain which values to copy literally, which to obtain privately and where to find them. Include safe sample hosts, ports and URLs, restart steps and a connectivity check. Never record live secrets.
3. **Run locally** — Give PowerShell commands from the project root in order, including prerequisites, approved migrations, test data, services, startup and exact browser URLs.
4. **Test the feature** — For each flow give the starting role and test data, page or API request, numbered actions, expected visible result or HTTP status, a relevant failure or permission check and cleanup. Use disposable data.
5. **Verification and next steps** — Record automated test commands, actual pass/fail results, untested paths, known issues, troubleshooting steps and any decision needed before continuing.

