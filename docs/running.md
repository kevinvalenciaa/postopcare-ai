# Running the app

The [README](../README.md#start-it) says how to start it. Then `GET http://localhost:8000/api/health` confirms that the API is running. This page has the rest.

## Settings

The sample sheet and the example guides work without this step. To paste your own sheet or draft a guide, copy the backend env template and set `OPENAI_API_KEY`:

```bash
cp src/backend/.env.example src/backend/.env
```

Without a key, the start page says that both are off, and the search still answers.

The backend reads these variables:

| Variable | Required | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | only to paste a sheet, draft a guide or check one with AI | Recognizes a pasted sheet and sorts it into lines, drafts lines from published pages, and checks the lines. Without it, all of these are off, and the start page says so |
| `OPENAI_MODEL` | no | One model for all of these. Without it, `gpt-6-luna` recognizes and sorts a sheet, and `gpt-6.1-terra` drafts a guide and checks one |
| `DATABASE_URL` | no | Defaults to `sqlite:///./postopcare.db` |
| `PUBLIC_BASE_URL` | no | Used to build the patient link on the printed guide and its QR code. Defaults to `http://localhost:3000`, which a phone can't open: see [Open a guide on a phone](#open-a-guide-on-a-phone) |
| `API_HOST` | no | The address that `python -m api.main` listens on. Without it, only this computer can reach the API. The `uvicorn` command takes `--host` instead. There is no sign-in, so with any other address, whoever reaches the API can spend money with your key |
| `PUBMED_API_KEY` | no | Higher PubMed rate limit |
| `PUBLIC_DEMO` | before anyone else can reach the app | `1` limits live AI. Off by default: see [Run it in public](#run-it-in-public) |
| `VISITOR_ADDRESS_HEADER` | in public, behind a proxy | The header in which the host's proxy gives the visitor's address |

The frontend reads `NEXT_PUBLIC_API_URL`, which defaults to `http://localhost:8000`.

## Run it in public

`PUBLIC_DEMO=1` turns on every limit. They are all in [`core/public_demo.py`](../src/backend/core/public_demo.py). Any value but `0`, `false`, `no` and `off` turns it on, so a typing mistake can't take the limits away.

- **What counts:** a new guide counts once, together with its AI check. Checking a guide again counts like a new one. It is counted before the model is asked, and stays counted if the request fails. If the model takes a sheet for something else, the visitor can try once more without using up another. A day starts at midnight UTC.
- **What it can cost:** one live guide sends at most five requests, and at most three of them to the dearer model. The demo sends none with more than 60,000 bytes, and a model reads at most one token per byte. It writes at most 25,000 tokens. With the default models, that is at most 57 cents for a live guide and $1.72 for a day. `OPENAI_MODEL` changes this.

- **What ends:** every guide but the three examples, a day after it was started. The page for handing over names that time. A new version doesn't start the day again. This also hides guides that you made before you turned the demo on. They stay in the database, and are back as soon as it is off.
- **Who can open a guide:** anyone with its address, since there is no sign-in. An address has 12 random letters and digits, so nobody can guess it or count up to it. The patient link doesn't give away the address of the review page. Search engines are asked not to list either.

A server also needs this:

- **The addresses:** `PUBLIC_BASE_URL` is the address of the pages, such as `https://demo.example`, and the API then accepts calls from there. `NEXT_PUBLIC_API_URL` is the address of the API, and has to be set before `npm run build`.
- **The visitor's address:** behind a host's proxy, every request seems to come from the proxy. The real address is in a header, which anyone can send too. Set `VISITOR_ADDRESS_HEADER` to the one that your host always sets itself, such as `Fly-Client-IP` or `CF-Connecting-IP`. If it is a list, such as `X-Forwarded-For`, the last address counts. Without this setting no header is trusted, and all visitors behind the proxy share one live guide a day.
- **A disk that stays:** the count is in the database. If a restart empties it, the day starts again.
- **A log without addresses:** uvicorn writes the address of every request to its log. `--no-access-log` turns that off.

## Back up the guides

They are all in `src/backend/postopcare.db`, unless `DATABASE_URL` says otherwise. While the API runs, the newest changes are in a second file beside it, `postopcare.db-wal`. A copy of `postopcare.db` alone can miss them, and can even be empty. This makes a full copy, also while the API runs. From `src/backend` with the venv active:

```bash
python -c "import sqlite3; sqlite3.connect('postopcare.db').backup(sqlite3.connect('backup.db'))"
```

To copy by hand, stop the API first, and take every file whose name starts with `postopcare.db`. To put a copy back, stop the API, delete those files and put the copy in their place, with `backup.db` renamed to `postopcare.db`. The database has to be on a disk of this computer, not on a network drive.

## After an update

You don't have to delete your database when you get a newer version of the app. The next start of the backend brings the examples up to date and keeps your own guides:

- **An example guide that has changed** gets another version with the new lines, the settled problems and the AI check. Its patient page, such as `/h/knee-demo`, and its review page keep their addresses and show the newer version. If nothing has changed, the start writes nothing.
- **What you made from an example stays the same.** That goes for each copy from **Change this guide**, for a guide you fitted to a patient, and for their links and QR codes. So an example that you fitted before the update still shows the older lines behind its own link. Fit it again to hand over the newer ones. If you handed it over without choosing anything, the link is the example's own address, which shows the newer version.
- **All three examples are updated together or not at all.** If that fails, the backend doesn't start, says why, and the older ones are still in the database.

## Open a guide on a phone

By default, the QR code on a printed guide holds `http://localhost:3000/h/...`. On a phone, `localhost` is the phone itself, so the code opens nothing. To try it, the phone has to be on the same Wi-Fi as your computer.

1. Find your computer's address on that network: `ipconfig getifaddr en0` on a Mac, or `hostname -I` on Linux. The next step uses `192.168.1.20` as an example.
2. Start the backend with that address, from `src/backend` with the venv active:

   ```bash
   PUBLIC_BASE_URL=http://192.168.1.20:3000 uvicorn api.main:app --reload --port 8000
   ```

3. Start the frontend from the repo root, with `npm run dev` or with `npm run build && npm run start`. If the computer has changed networks, restart it: in development, Next.js only serves the addresses that the computer had at the start. If a firewall asks, allow incoming connections for Node.
4. On the computer, approve a guide at `http://localhost:3000`, open its patient page and click **Print**. Scan the code from the preview or from paper. Guides that you approved before get the new address too.

Only patient pages work on the phone. The other pages need `localhost`, because the API accepts browser calls from the same machine only.

## Sort a sheet from the command line

This sends a text file to OpenAI with your own key and prints the lines. It saves nothing. From `src/backend` with the venv active:

```bash
python -m core.sheets my_sheet.txt
```

## Draft a guide from the command line

The start page does this too. With a key and the backend running, it drafts a guide for one of the three surgeries with sources: `inguinal-hernia-repair`, `keyhole-gallbladder-removal` or `knee-replacement`. With its AI check, it takes about 20 seconds and costs about 3 cents. `daytimePhone` and `afterHoursPhone` can be added.

```bash
curl -X POST http://localhost:8000/api/guides/drafts \
  -H 'Content-Type: application/json' -d '{"surgeryId": "knee-replacement"}'
```

Open `http://localhost:3000/guides/{id}/review` with the `id` from the answer.

## Find papers

This prints matching PubMed papers, with links, for an author to read. From `src/backend` with the venv active:

```bash
python -m ingestion.pubmed_scraper --procedure "knee replacement"
```

Any name on the list of surgeries works, such as "TKR", and PubMed is asked for the medical name. If the name is unclear, the command says which surgeries it could mean. It leaves out abstracts and saves nothing, because publishers may hold the copyright.

## Tests

CI runs `pytest`, lint and the browser tests on every pull request. None of them needs an API key: a small local server stands in for OpenAI.

Backend tests, from `src/backend` with the venv active:

```bash
pip install -r requirements.lock
pytest
```

How well sheets are sorted and mistakes are found is measured by hand, with a key: see [`tests/evals`](../src/backend/tests/evals/README.md). The page `/how-we-tested` shows the results.

Lint and browser tests, from the repo root with the same venv active:

```bash
npm run lint
npx playwright install chromium
npm run test:e2e
```

The browser tests start the API and the frontend themselves, so stop your own first: ports 3000 and 8000 have to be free.
