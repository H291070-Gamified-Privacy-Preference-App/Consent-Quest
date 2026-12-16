# Setting up the research database (Supabase): step by step

This guide assumes you have never used Supabase or SQL before. It takes about 20 minutes.
You only do it once. Afterwards, every player who says "yes" on the research consent screen
sends their answers to your database automatically.

**Before you start collecting real players' data, get ethics approval** (see the last section).
You can do all the setup and testing below before approval: just don't share the link publicly yet.

---

## What you're building, in one paragraph

Supabase is a free hosted database (Postgres) with a website to manage it. The game talks to it
over the internet using two values: the **Project URL** (the database's address) and the
**publishable key** (a public key that is safe to put inside the game). The file `schema.sql`
creates four tables and a set of rules: with the publishable key, players can only *add* rows,
never read or change anyone's data. You read the data with a separate **secret key**, which
never goes in the game.

| Table | One row is |
|---|---|
| `subjects` | one player: a random ID like `u_1a2b3c4d`, plus a scrambled secret that lets them delete their own data later |
| `observations` | one decision, exactly one line of the old `observations.jsonl` |
| `profiles` | one finished session's `profile.json` |
| `events` | a finished chapter, or how the player handled the opening banner |

---

## Step 1: Create a Supabase account and project

1. Go to **https://supabase.com** and click **Start your project** (or **Sign in**).
2. Choose **Continue with GitHub** and sign in with the GitHub account that owns the repo.
   (Email sign-up also works.)
3. If asked to create an **organization**, give it any name (for example `CG4001 FYP`),
   type **Personal**, plan **Free**. Click **Create organization**.
4. Click **New project** and fill in:
   - **Project name:** `consent-quest`
   - **Database password:** click **Generate a password**, then **save it in your password
     manager**. The game doesn't need it, but you might later.
   - **Region:** **Southeast Asia (Singapore)**, the one closest to your players.
   - Leave everything else as it is.
5. Click **Create new project** and wait 1 to 2 minutes until the dashboard stops showing
   "Setting up project".

> The Free plan pauses a project after about a week with no activity. If that happens,
> open the dashboard and click **Restore project**. Nothing is lost. During data collection
> the players keep it active.

---

## Step 2: Create the tables (run `schema.sql`)

1. Open the file `web/supabase/schema.sql` from the repo in Notepad or VS Code.
2. Select everything (**Ctrl+A**) and copy it (**Ctrl+C**).
3. In the Supabase dashboard, use the left sidebar and click **SQL Editor** (the icon looks
   like `>_`).
4. Click **+ New query** (or the **+** at the top of the list). An empty editor opens.
5. Click inside the editor and paste (**Ctrl+V**).
6. Click the green **Run** button at the bottom right (or press **Ctrl+Enter**).
7. Supabase may show a warning that the query contains **destructive operations**. That's
   because the file removes old versions of its own rules before recreating them (so it's
   safe to run twice). Click **Run this query** to confirm.
8. Underneath you should see **"Success. No rows returned"**. That means it worked.

If you see a red error instead, check that you copied the whole file (it starts with
`-- Consent Quest research database` and ends with `grant execute ... to anon;`) and run it
again. Running it more than once is safe.

### Check it worked

1. In the left sidebar click **Table Editor**.
2. You should see four tables: `events`, `observations`, `profiles`, `subjects`.
   They are empty for now.
3. None of them should have a red **Unrestricted** label. If one does, the rules
   (row level security) didn't get switched on: run `schema.sql` again.

---

## Step 3: Copy the Project URL and the publishable key

1. In the left sidebar, click the **gear icon (Project Settings)** at the bottom, then **API Keys**.
2. If the page shows a **Create new API keys** button, click it. This creates a
   **publishable key** and a **secret key**. (Older projects also have the "legacy" `anon` and
   `service_role` keys. The game accepts either, but Supabase is retiring the legacy ones by the
   end of 2026, so use the new ones.)
3. Copy the **publishable key**. It starts with `sb_publishable_`.
4. Find the **Project URL**: click the **Connect** button at the top of the dashboard, or go to
   Project Settings and look for the URL. It looks like `https://abcdefghijklmnop.supabase.co`.

Keep both somewhere handy for the next two steps.

> **Never put the secret key (`sb_secret_...`) in the game, in `.env.local`, in GitHub, or in
> a chat.** Anyone with it can read and delete all your data. It's only for the export script
> on your own computer (Step 6).

---

## Step 4: Test it on your own computer first

1. In the repo, open the `web` folder. Copy `.env.example` and rename the copy to `.env.local`.
   (In VS Code: right-click → Copy, Paste, then rename. Windows may hide the leading dot in
   Explorer, so VS Code is easier.)
2. Open `.env.local` and replace the two example values with yours:
   ```
   VITE_SUPABASE_URL=https://abcdefghijklmnop.supabase.co
   VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_xxxxxxxxxxxxxxxxxxxxxx
   ```
   Save. (`.env.local` is git-ignored, so it won't be committed.)
3. In a terminal: `cd web`, then `npm install` (first time only), then `npm run dev`. Open the
   link it prints (usually http://localhost:5173).
4. Answer the banner any way you like. You should now also see the **Research consent
   (this one is real)** screen. If you don't, the two values weren't picked up: check the file
   name is exactly `.env.local` inside `web/`, then stop `npm run dev` (Ctrl+C) and start it again.
5. Click **Yes, share my anonymous play data**, then play a few requests in **Work a shift**.
6. Back in Supabase, open **Table Editor → observations** and click the refresh icon. You should
   see one row per stamp. The `doc` column holds the exact observation JSON.

To start over as a brand-new player, open **Settings → Reset all saved data** in the game.
That also deletes your test rows from Supabase, which tests the withdrawal feature.

---

## Step 5: Turn it on for the published game (GitHub)

1. On GitHub, open the repo → **Settings** → **Secrets and variables** → **Actions**.
2. Click the **Variables** tab (not Secrets), then **New repository variable**, twice:
   - Name `VITE_SUPABASE_URL`, value: your Project URL
   - Name `VITE_SUPABASE_PUBLISHABLE_KEY`, value: your publishable key
3. Still in **Settings**, open **Pages**. Under **Build and deployment → Source**, choose
   **GitHub Actions**.
4. Push to `main` (or open the **Actions** tab, pick **Web**, click **Run workflow**).
   When it finishes, the game is live at `https://<org-or-user>.github.io/Consent-Quest/`.
   The Pages settings page shows the exact link.

---

## Step 6: Get the data out (for you and Neeraj)

**Quick look:** **Table Editor** shows the rows. You can also use the **SQL Editor** and run, for example:

```sql
select count(*) as players from subjects;
select count(*) as decisions from observations;
select doc from observations order by created_at desc limit 20;
```

**Export in the old `output/` folder layout** (what the model reads), from the `web` folder in
**PowerShell**:

```powershell
$env:SUPABASE_URL = "https://abcdefghijklmnop.supabase.co"
$env:SUPABASE_SECRET_KEY = "sb_secret_..."      # Project Settings > API Keys > Secret keys > reveal
python tools/export_supabase.py --out export
python ../contract/validate.py export/*/*/observations.jsonl
```

You get `export/<player>/<session>/observations.jsonl` and `profile.json`, plus
`export/all_observations.jsonl` with everything in one file. Close PowerShell afterwards so the
secret key isn't left in the session, and don't commit the `export/` folder.

---

## Troubleshooting

| What you see | What to do |
|---|---|
| No research consent screen in the game | `.env.local` is missing or misnamed, or you didn't restart `npm run dev`. For the published game: check the two GitHub **variables** (exact names) and re-run the **Web** workflow. |
| Consent screen appears but no rows arrive | Open the browser console (F12 → Console). `upload failed 401` means the key is wrong, so copy the publishable key again. `404` means `schema.sql` wasn't run, or the URL is wrong. Rows wait in the browser and are retried every 30 seconds, so nothing is lost while you fix it. |
| `permission denied` or `new row violates row-level security` | Run `schema.sql` again. It recreates the rules. |
| Project shows **Paused** | Click **Restore project** in the dashboard. |
| You accidentally shared the secret key | Project Settings → API Keys → delete that secret key and create a new one. The game is unaffected. |

---

## Before you collect real data: ethics

- NUS research with human participants usually needs **IRB / departmental ethics approval**.
  Ask your supervisor which route applies.
- Tell the reviewers that the opening banner is a **mild deception** (a fake company), that what
  players do with it is recorded, and that **Chapter 4 is the debrief**. The banner result is only
  uploaded if the player says yes on the real consent screen.
- Fill in the **[bracketed]** parts of `content/intro/research_consent.json` (who sees the data,
  how long you keep it, a contact email) so they match your approved application.
