# NerdAccess

Live at **https://nerdaccess.store**.

Customers upload documents. Your reviewers read them and send back written feedback and marked-up files.

## What's in it

**Customers**
- Create an account (name, email, mobile number), upload a PDF, Word (.doc/.docx), ODT, RTF or TXT file (up to 25 MB) with instructions
- Track progress (Submitted → In review → Completed) and answer reviewer questions ([the full journey](docs/JOURNEY.md))
- Watch a live timer while their document is reviewed (about 20 minutes by default), then read the feedback and download reviewed files
- Get a text and an email the moment feedback is sent; update their mobile number under Account

**Admins / reviewers** (`/admin`)
- Review queue with tabs, search by title, customer or reference (`CA-00012`), a time-left/overdue column, overdue count in the tab title, and on-time rate for the last 7 days. Refreshes itself every minute
- Review workspace: customer instructions, original download, in-page text preview (DOCX, ODT, PDF, TXT), assign/claim, status
- **Send results**: written feedback plus reviewed files. Drafts stay hidden from the customer until sent, and sending emails them
- Messages to the customer, or internal notes they never see; "mark as waiting on customer" for questions
- Users list (searchable by phone) and per-user history; every text's outcome is logged on the submission timeline for reviewers

**Built in:** password hashing, CSRF protection, login throttling, session rotation, file-type checks by content (not just extension), files stored outside the web root under random names, owner/admin-only downloads, security headers.

## Design

Paper on a grey desk, marked up in red pen. Headlines in Newsreader, interface text in Instrument Sans, and Caveat handwriting only for things a reviewer wrote. Fonts are self-hosted in `app/static/fonts` (OFL licences alongside), so pages load no third-party resources and the CSP stays `'self'`-only. Colour pairs meet WCAG AA contrast.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # set SECRET_KEY
flask --app wsgi create-admin # your reviewer login
flask --app wsgi run --debug  # http://localhost:5000
```

Customers sign up at `/register`. Admins log in at `/login` and land on the queue.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

GitHub runs the suite on every pull request, and also checks that the production image starts. To try the app by hand on a test copy (demo accounts, Paystack test payments, the SMS sandbox and a run-through checklist), see [docs/TESTING.md](docs/TESTING.md). [docs/JOURNEY.md](docs/JOURNEY.md) shows what happens after a customer uploads: statuses, the timer, and who is told what.

**Admin > Messages** lists every email and text the site has tried to send, and whether it went out.

## Deploy

**Live setup: one DigitalOcean Droplet with Docker and Caddy (automatic HTTPS). Step by step: [docs/DEPLOY.md](docs/DEPLOY.md).** The notes below apply to any host.

Any host that runs Python with a **persistent disk** works (Render, Railway, Fly.io, a VPS). SQLite and uploads both live on that disk.

1. Set `APP_ENV=production`, a long random `SECRET_KEY`, `BASE_URL`, and `SESSION_COOKIE_SECURE=1`. Set `REVIEW_MINUTES` if your promise differs from 20 minutes.
2. Point `DATABASE_PATH` and `UPLOAD_DIR` at the persistent disk (the Dockerfile uses `/data`).
3. Start command: see `Procfile` (gunicorn). Or `docker build -t checkassist . && docker run -p 8000:8000 -v checkassist-data:/data --env-file .env checkassist`.
4. Run `flask --app wsgi create-admin` once on the server.
5. For email, set the `SMTP_*` values (any provider: Postmark, SES, Resend, Mailgun…). Without them, notifications are in-app only, and Admin > Messages shows what wasn't sent.
6. For texts, set `SMS_PROVIDER` to `africastalking` or `twilio` plus that provider's keys (see `.env.example`), and `DEFAULT_COUNTRY_CODE` if customers will type local numbers. Test with `AT_USERNAME=sandbox` first. Without a provider, sending results still works and the timeline notes that no text went out.

## Blog

Admins write at **Blog** in the admin menu (`/admin/blog`); readers see `/blog`.

- **Writing**: a full-page editor with a cover image, title, subtitle and a formatting toolbar (headings, bold, italics, strikethrough, links, quotes, lists, code, images, dividers). Shortcuts: `##` + space for a heading, `-` for a list, `>` for a quote, `1.` for a numbered list, Ctrl/Cmd+K for a link. Pasting from Word or Google Docs keeps the structure and drops the styling.
- **Drafts save themselves** a moment after you stop typing. Nothing is public until you press **Publish**. Pick a future publish time to schedule a post instead. Published posts change only when you press **Update**, so half-finished edits never go live. **Preview** shows exactly what readers will see.
- **Addresses** come from the title. If you change a published post's address, the old one redirects to the new one.
- **Images** are re-encoded on upload (which also removes location data and other metadata) and saved in three sizes: full width, a smaller one for cards and phones, and a 1200×630 crop used when the post is shared on social media. They're stored under `UPLOAD_DIR/blog`, so back that folder up with the rest of your uploads.
- **Safe by design**: everything you write is cleaned to a short list of allowed HTML before it's saved, and again before it's shown (`app/richtext.py`), so a paste or a compromised admin account can't put scripts on the public site. Only images uploaded here can appear in posts.
- **Search**: each post gets its own title, description, canonical URL, share image and BlogPosting structured data. Live posts go into the sitemap; drafts and scheduled posts don't. Readers can follow `/blog/feed.xml` (RSS). The blog link appears in the header, footer and home page once the first post is live.

## Search engines (SEO)

**What's public.** The home page, pricing, five service pages (`/essay-review`, `/proofreading`, `/citation-check`, `/dissertation-review`, `/personal-statement-review`), `/how-we-review`, and three guides (`/turnitin-similarity-score`, `/ai-detection`, `/chegg-alternative`). The guides answer what students search for around Turnitin, AI detectors and Chegg while saying plainly that this is a human review: not Turnitin, not an AI detector, and not a way around one. `tests/test_seo.py` fails if a public page starts promising otherwise. They're listed in one place, `PAGES` in `app/seo.py`, which sets each page's title, description, canonical URL, share tags, structured data (schema.org Organization, WebSite, Service with prices) and sitemap entry. Prices and the review time in titles and descriptions come from `app/pricing.py` and `REVIEW_MINUTES`, so they can't drift.

**Everything else is hidden by default.** Any page not in `PAGES` is sent with `X-Robots-Tag: noindex` (login, sign-up, documents, billing, admin, error pages), and `robots.txt` keeps crawlers out of the logged-in areas. A new page stays out of search until you add it to `PAGES`; bump its `updated` date when you change its content.

**Indexing is off until production.** With `APP_ENV` anything but `production`, `robots.txt` blocks everything and every page is noindex, so a staging copy never competes with the live site.

**Going live**
1. Set `APP_ENV=production` and `BASE_URL` to the real address (canonical links and the sitemap use it). Optionally set `REDIRECT_TO_BASE_URL=1` so `www.` or your host's default address redirect to it.
2. Add the site to [Google Search Console](https://search.google.com/search-console). A Domain property (verified by DNS) covers every host name; or use the HTML-tag method and put the code in `GOOGLE_SITE_VERIFICATION`.
3. Submit `https://nerdaccess.store/sitemap.xml` there, and request indexing for the home page and the five service pages.
4. In Bing Webmaster Tools, import the site from Search Console (Bing also feeds DuckDuckGo and others).
5. Set `SUPPORT_EMAIL`: a visible contact address helps both trust and Paystack's account review.

**Speed.** Static files get a content hash in their URL and a one-year cache; fonts are trimmed to the weights the site uses. Turn on gzip or Brotli at your host or CDN if it isn't on already (style.css drops from about 37 KB to under 9 KB).

## Review time and the timer

**Stopwatch, never a countdown.** After uploading, customers see a timer counting up from 0:00: how long their review has taken so far. It's on the document page (with a ring that sweeps once a minute), in the browser tab title, and on their dashboard. Customers are never shown time remaining, an expected-by time or a deadline; when feedback is sent they see how long it took ("3 minutes after you uploaded"). Timers use the server's clock, so a phone set to the wrong time still shows the right figure.

**The open page keeps itself current.** It checks every 15 seconds for changes (picked up, question asked, feedback sent) and refreshes; if the customer is typing, it shows a banner instead so nothing is lost.

**Fair clock.** While a reviewer waits for the customer to answer a question, the timer pauses (customers see it frozen with "paused"), and that time doesn't count toward any figure.

**`REVIEW_MINUTES` (default 20) is for reviewers only.** In the queue and workspace the same count-up time turns amber in the last 5 minutes and red past the target, and the queue header shows the overdue count and 7-day on-time rate. The homepage's "about 20 minutes" line also comes from this setting; set it to 0 to hide that line and the reviewer highlighting.

## Pricing

Prices live in one place, `app/pricing.py`; the pricing page, homepage section and FAQ all read from it. Current list: single check $6.49, 10 checks $49.99 ($5 each, save 23%), 20 checks $89.99 ($4.50, save 31%), 55 checks $199 ($3.62, save 44%, marked Best value). All are paid once; the monthly plan's code is kept but no price list offers it. One check covers a document up to 10,000 words (`WORDS_PER_CHECK`); packs last 12 months; monthly checks carry over one month.

`tests/test_pricing.py` fails if an edit breaks the ladder: a bigger option must cost less per check, save at least 5 points more than the one before, and the monthly plan must be the cheapest per check.

## Payments (Paystack)

Customers buy checks on **Checks** (or from the pricing page) and pay on Paystack's checkout. Each upload spends one check per 10,000 words, counted from the file; formats we can't read (old .doc, scanned PDFs) use one check, and reviewers can refund from the document page.

**Set up**
1. In the Paystack dashboard, copy your secret key into `PAYSTACK_SECRET_KEY` (start with the test key).
2. Set the webhook URL to `https://nerdaccess.store/billing/webhook` and the callback URL to `https://nerdaccess.store/billing/callback` (the app also sends the callback with each payment).
3. Run `flask --app wsgi paystack-create-plan` once and set `PAYSTACK_MONTHLY_PLAN_CODE` to the code it prints.
4. Test a pack and the monthly plan with Paystack's test cards, then switch to the live key.

**How it's kept safe**
- Checks are added only after we verify the transaction with Paystack and the amount and currency match what we charged.
- Webhooks are accepted only with a valid `x-paystack-signature` (HMAC-SHA512 of the body with your secret key).
- Each payment adds checks once, however often Paystack retries; renewals are recorded by transaction and invoice, and a subscription can't be credited twice within 20 days.
- Spending and the balance check happen in one database transaction, so two uploads at once can't overspend.
- Every change is in a ledger the customer sees on their Checks page and admins see on the user's page.

**Monthly plan**: card only (renewals need a saved card). Each paid month adds 80 checks that last two months (this month plus one carried over). Customers can update their card or cancel from the Checks page; a failed renewal emails them.

**Currency**: the public site is in USD; the private Kenya link is in KES (below). Both price lists are in `PRICES` in `app/pricing.py`. Paystack Kenya charges 3.8% on international cards, 2.9% on local cards and 1.5% on M-Pesa. Check that USD is switched on for your Paystack account.

## The Kenya link (/local)

`https://nerdaccess.store/local` is a private page for the clients you choose to share it with: local prices in Kenyan shillings, M-Pesa or card through Paystack, and mobile numbers like 0712 345 678 accepted without +254.

- **Who pays in KES**: anyone who opens the link and then signs up; anyone signed in who opens it and taps "Use shilling prices on my account"; and any account you switch on its admin page ("Pays in"). Everyone else, including search engines, only ever sees USD. The public /pricing page sends local visitors back to /local (or to their Checks page once signed in), so the local price list lives only on the local side.
- **Kept out of search**: the page is sent with `noindex`, isn't in the sitemap, and isn't linked from the public site. It's deliberately *not* in robots.txt, which anyone can read. It still has a proper WhatsApp/social preview.
- **Prices**: KSh 199 a check, 5 checks for KSh 900, 10 for KSh 1,700 (`PRICES["KES"]` in `app/pricing.py`). No monthly plan locally. These are well below the USD prices (KSh 199 is about $1.55), and the link is the only gate, so anyone it reaches can pay them, including with a foreign card. Watch Payments for local sign-ups you don't recognise, and move the link if it spreads.
- **Moving or closing the link**: set `LOCAL_LINK_PATH` (e.g. `/karibu`), or leave it empty to switch the page off. Accounts already on KES keep it.
- **Admin**: Payments shows how many people signed up through the link and how many accounts pay in KES, with 30-day totals per currency.

**Admins** can add or remove checks with a reason (for example a manual M-Pesa payment), refund an upload's checks once, and see all payments under **Payments**.

## Where integrations plug in

| Later | Where |
|---|---|
| Cloud file storage (S3, R2) | `app/storage.py`: add a class with `save`, `path`/streaming, `delete` |
| Email provider API, Slack, WhatsApp, webhooks | `app/notify.py`: every notification already flows through `notify()` |
| Another SMS gateway | `app/sms.py`: add a function to `PROVIDERS` |
| Payments before review | gate `portal.new_submission` in `app/user_views.py` |
| Postgres | `app/db.py` + `schema.sql` (queries are plain SQL) |

## Before launch

- Decide the copy that's yours to make: pricing, terms of service and privacy policy (you're storing people's documents). The homepage's privacy promises must stay true if you add integrations.
- Decide how long you keep files, then add a cleanup job.
- Back up the `/data` disk.
