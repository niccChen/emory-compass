# Deployment Guide

**Current production:** website <https://emorycompass.com> (Vercel; `www.emorycompass.com` and
`emory-compass.vercel.app` redirect there), API <https://lucylqccc-emory-compass-api.hf.space> (Hugging Face Space
`lucylqccc/emory-compass-api`).

Emory Compass runs as two services plus the Supabase project the team already uses:

| Piece | Host | Free tier | Deploys from |
|---|---|---|---|
| Website (Next.js, `frontend/`) | [Vercel](https://vercel.com) | Hobby | Every push to `main` (Vercel's GitHub integration) |
| API (FastAPI, `backend/`) | [Hugging Face Spaces](https://huggingface.co/spaces), Docker | CPU basic: 2 vCPU, 16 GB RAM | Every push to `main` that touches the backend (`.github/workflows/deploy-api.yml`) |
| Accounts, saved plans, email reminders | Supabase | Free | Already set up (see [DATA_GUIDE.md](DATA_GUIDE.md) and [EMAIL_REMINDERS.md](EMAIL_REMINDERS.md)) |

**Why Hugging Face for the API.** The API loads a sentence-transformers embedding model and a FAISS index, which
needs roughly 1–2 GB of memory. Render's and Koyeb's free tiers stop at 512 MB, which is not enough. A free
Docker Space has 16 GB and needs no credit card.

**What the API image contains.** The [`Dockerfile`](../Dockerfile) installs CPU-only PyTorch and the backend,
then runs the same step as `make assets` to download the embedding model and build the search index for
`backend/data/seed_catalog.json`. The deployed API therefore uses the bundled catalog
(`COMPASS_CATALOG_SOURCE=json`), and its index always matches that catalog. To publish catalog changes, commit
`seed_catalog.json` (after `make sources test`) and push; the API rebuilds itself. Keep running `make load` as
before so Supabase holds the same data.

Setup takes about 30 minutes the first time. One person with admin rights on the GitHub repository should do it.

## 1. Deploy the API to Hugging Face

1. Create a Hugging Face account (or an organization for the team) at <https://huggingface.co/join>.
2. Go to **New Space**:
   - **Space name:** `emory-compass-api`
   - **SDK:** Docker → **Blank**
   - **Hardware:** CPU basic (free)
   - **Visibility:** Public. The website calls the API from each visitor's browser, which cannot send a
     private token.
3. Create an access token at **Settings → Access Tokens → Create new token**: type *Fine-grained*, with
   **write** access to that one Space only. Copy it.
4. In GitHub, open the repository's **Settings → Secrets and variables → Actions**:
   - **Secrets** tab → *New repository secret*: name `HF_TOKEN`, value the token from step 3.
   - **Variables** tab → *New repository variable*: name `HF_SPACE`, value the Space id, for example
     `your-team/emory-compass-api`.
5. Open the **Actions** tab → **Deploy API** → **Run workflow** on `main`. The workflow uploads the backend;
   the Space then builds the image (8–12 minutes the first time) and starts it.
6. In the Space, open **Settings → Variables and secrets** and add:

   | Name | Kind | Value |
   |---|---|---|
   | `FRONTEND_ORIGIN` | Variable | Your Vercel URL from step 2, for example `https://emory-compass.vercel.app` (no trailing slash). Set a placeholder for now and update it after step 2. |
   | `COMPASS_LLM_MODE` | Variable | `auto` (uses OpenAI when a key is set, otherwise the built-in heuristic stages) |
   | `OPENAI_MODEL` | Variable | Optional override. The backend defaults to `gpt-6-luna`. |
   | `OPENAI_API_KEY` | Secret | Optional. Turns on the LLM planning, answer and evidence-review stages. |

   Saving a variable restarts the Space.
7. Check it: open `https://<owner>-emory-compass-api.hf.space/api/health`. It should return
   `{"status":"ok", ... "catalog_source":"json"}`. Interactive API docs are at `/docs`.

## 2. Deploy the website to Vercel

1. Sign in at <https://vercel.com> with GitHub and choose **Add New → Project**. Import
   `niccChen/emory-compass` (grant Vercel access to the private repository when asked).
2. Set **Root Directory** to `frontend`. Vercel detects Next.js; keep the default build settings.
3. Under **Environment Variables**, add:

   | Name | Value |
   |---|---|
   | `NEXT_PUBLIC_API_BASE_URL` | The Space URL from step 1.7, for example `https://your-team-emory-compass-api.hf.space` |
   | `NEXT_PUBLIC_SUPABASE_URL` | Same value as in your `frontend/.env.local` |
   | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Same value as in your `frontend/.env.local` |

   These three are public configuration (they ship to the browser); the Supabase key is protected by
   row-level security. Never add `SUPABASE_DB_URL` or `OPENAI_API_KEY` to Vercel.
4. Click **Deploy**. Note the production URL, for example `https://emory-compass.vercel.app`.

## 3. Connect the pieces

1. **API → website (CORS):** set `FRONTEND_ORIGIN` on the Space to the Vercel production URL.
2. **Sign-in redirects:** in Supabase, open **Authentication → URL Configuration**:
   - **Site URL:** the Vercel production URL.
   - **Redirect URLs:** add `https://<your-vercel-domain>/**`. Keep `http://localhost:3000/**` for local work.
3. **Email buttons:** in Supabase, open **Edge Functions → Secrets** and set `APP_URL` to the Vercel production
   URL, so reminder and test emails open the live `/plan` page.

## 4. Optional: use emorycompass.com

The team already owns `emorycompass.com` and has verified it for sending email. To serve the website there:

1. In Vercel, open the project → **Settings → Domains** → add `emorycompass.com` (and `www.emorycompass.com`).
2. Vercel shows the DNS records to add at the domain registrar (an `A` record for the apex and a `CNAME` for
   `www`). Add only those. **Do not remove or change the existing email records** (`MX`, `TXT`/SPF, DKIM and
   any `send` or `resend` subdomain records), or verified email sending stops working.
3. When the domain shows *Valid Configuration*, repeat section 3 with `https://emorycompass.com`.

## 5. Day-to-day

- **Releasing:** merge to `main`. Vercel redeploys the website in about a minute. If the backend changed,
  **Deploy API** runs and the Space rebuilds in about 5–10 minutes. Pull requests get a Vercel preview URL;
  previews talk to the production API, which only accepts the production origin, so test API calls locally or on
  production.
- **Before a demo:** a free Space goes to sleep after 48 hours without traffic, and the first request then takes
  1–2 minutes while it wakes up. Open `/api/health` a few minutes before presenting.
- **Costs:** everything above is free. If `OPENAI_API_KEY` is set, every visitor's question can make billable
  OpenAI calls, because the API is public. Set a monthly budget limit in the OpenAI dashboard, or use
  `COMPASS_LLM_MODE=off` on the Space to run without OpenAI.
- **Image check:** the **API image** workflow (`.github/workflows/docker.yml`) builds the same container on every
  backend change, starts it, and runs one search, so a broken Dockerfile is caught before it reaches the Space.

## 6. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Browser console shows a CORS error | `FRONTEND_ORIGIN` on the Space does not exactly match the site's origin (scheme, domain, no trailing slash). |
| Site loads but every search fails | `NEXT_PUBLIC_API_BASE_URL` is wrong, or the Space is asleep or still building. Open `/api/health`. Changing a `NEXT_PUBLIC_` variable needs a Vercel **Redeploy**. |
| Sign-in link sends people to `localhost` | Supabase **Site URL** still points to localhost (section 3.2). |
| Space build fails | Open the Space's **Logs → Build**. The same build runs in the **API image** workflow; reproduce locally with `docker build -t emory-compass-api .`. |
| `/api/health` returns 503 | The catalog or search assets failed to load; the Space's **Logs → Container** shows the exception. |
| Deploy API was skipped | `HF_TOKEN` (secret) or `HF_SPACE` (variable) is missing in the GitHub repository settings. |

## Running the production image locally

With Docker Desktop running:

```bash
docker build -t emory-compass-api .
docker run -p 7860:7860 -e COMPASS_LLM_MODE=off emory-compass-api
```

Then set `NEXT_PUBLIC_API_BASE_URL=http://localhost:7860` in `frontend/.env.local` and run `make frontend`.
