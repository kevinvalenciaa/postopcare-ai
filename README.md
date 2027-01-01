# PostOpCare AI

> Checks a clinic's recovery sheet for what is missing, vague or contradictory, and turns it into a guide for patients once a clinician approves it.

| 1. Say what surgery it was | 2. Settle what the check finds |
| :---: | :---: |
| <img src="docs/images/search.png" width="400" alt="The search on the start page. “Lap chole” finds laparoscopic gallbladder removal, with a guide that is ready."> | <img src="docs/images/problem.png" width="400" alt="A problem on the review page: “No heavy lifting” doesn’t say how many pounds or when the limit ends. The boxes for both are filled in, and the finished line is shown."> |
| **3. The patient opens it on a phone** | **4. Or takes it home on paper** |
| <img src="docs/images/patient-page.png" height="400" alt="The patient page on a phone, with a red “Get help” button at the top and the advice for the day below."> | <img src="docs/images/printout.png" height="400" alt="The first page of the printout: when to call 911, and when to call the clinic."> |

**This is a prototype with a demo clinic. Don't use it for real patients.** No clinician has reviewed any guide, and there is no sign-in. The checks compare wording and numbers. They don't judge medical advice, and they can miss things.

## Start it

You need Node.js 20+ and Python 3.11+. You don't need an API key.

```bash
git clone https://github.com/kevinvalenciaa/postopcare-ai.git
cd postopcare-ai
npm install
cd src/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

In a second terminal, from the `postopcare-ai` folder:

```bash
npm run dev
```

Open `http://localhost:3000`.

## Try it

- **See the whole way in two minutes:** click **Try the sample sheet**. It is a gallbladder surgery sheet with four problems: one missing line, one contradiction, one vague limit and one rule that no source covers. A slim bar leads you from the first problem to the patient page in six steps. Close it if you'd rather look around by yourself.
- **See a finished guide:** search for "lap chole", "inguinal hernia repair" or "knee replacement" and click **Open the guide**. **See how it was checked** shows what was changed and kept in each. These examples come with the app, with sample values in place of a surgeon's limits. No clinician has reviewed them.
- **Use your own sheet, or start from published pages:** this needs an [OpenAI key](docs/running.md#settings). Paste a standard sheet, not one filled in for a patient. Pasted text is sent to OpenAI.

## How it works

1. **It starts with a sheet or with published pages.** A clinic pastes its sheet, for any surgery, and an AI model sorts it into lines. The model answers with numbers and labels only, so every line starts out in the clinic's own words. For three surgeries, a clinic without a sheet can start from a draft of published pages, with the exact passage beside each drafted line.
2. **Rules and AI check it.** Rules in code look for missing topics, vague limits, contradictions, lost "don'ts" and changed numbers. If a draft leaves out a "don't" or a time limit from its pages, they ask about it. With a key, an AI model then looks for mistakes that no rule sees. It can only point at a line, never change one.
3. **A clinician decides.** They settle each problem, set the limits and approve the guide. The app never proposes a number of its own. After approval, nobody can change that version.
4. **Staff hand it over.** They can fit it to one patient in a few taps, and nothing about the patient is saved. The patient gets it on paper, by QR code or by link. The app never sends anything to a patient.

## How well it works

The page **How we tested** at `http://localhost:3000/how-we-tested` has every result, and what was missed, word for word. In short, measured in December 2026:

- **The check found 56 of 60 mistakes** that were planted in made-up guides. Our goal was 95%, so it misses that by one. The rules alone found 22.
- **The AI raised 4 false alarms** on 35 guides like real ones, never more than one in a guide.
- **Sorting kept all 285 reasons to get help,** counted over 19 made-up sheets that were pasted three times each.
- **112 of 117 drafted lines** said what the passage beside them says. The check found the other 5.
- **A typical guide** takes 10 to 21 seconds and costs 0.8 to 2.5 cents.

**Not tested:** no clinic has used it, no sheet came from a real clinic, and nobody has tried a real phone, a real printer, a screen reader or a browser other than Chromium. The [test texts, all results and the commands](src/backend/tests/evals/README.md) are in this repository.

## Running it in public

The app is made for your own computer, where nothing is limited. Before anyone else can reach it, set `PUBLIC_DEMO=1` for the backend. Then:

- **Live AI has a daily limit:** 3 new guides for everyone together, and 1 for each visitor. Another AI check of a guide counts like a new one, and so does a request that fails. At the limit, the start page says so and offers the sample sheet and the three example guides, which use no AI.
- **A day costs less than $2,** even if every request is as long as the app allows and the model writes as much as it may. Three usual guides cost less than 10 cents. This holds for the default models at the prices of December 2026.
- **Visitors' guides end after a day.** The pages where someone makes a guide or hands it over say so in advance, and its links say so afterwards. The guides stay in the database, but nobody can open or change them. The sample sheet and the three examples never end, and nobody can change an example.
- **Set a hard limit on your OpenAI project too.** The app only counts its own requests, so it can't help if your key gets out.
- **No address of a visitor is stored.** To count visitors, the app keeps a hash of their network address, mixed with a random value that changes every day. The first live guide of a new day deletes the old ones.

[Running the app](docs/running.md#run-it-in-public) says what else a server needs, such as the setting for a host's proxy.

## Read more

| File | What it covers |
| --- | --- |
| [Screens](docs/screens.md) | What works today, screen by screen |
| [Finding a surgery](docs/surgery-search.md) | The list of 65 surgeries, and when the search asks back |
| [Pasted sheets](docs/pasted-sheet.md) | How a sheet becomes lines, and what the app does when it isn't sure |
| [Drafts](docs/drafting.md) | How a guide is drafted from published pages, and which lines are dropped |
| [The AI check](docs/ai-check.md) | What the AI looks for, and what it can't do |
| [Review and approval](docs/review.md) | What a clinician can change, and what has to be settled |
| [Handing over](docs/handing-over.md) | How a guide is fitted to one patient |
| [Running the app](docs/running.md) | Settings, backing up the guides, opening a guide on a phone, the command line and the tests |
| [API](docs/api.md) | Every endpoint |
| [Architecture](docs/architecture.md) | What it is built with, where things are, and why |

## Roadmap

- Optional translation pass (Spanish first) once the English pipeline is stable
- Procedure-specific evidence freshness checks
- Optional Postgres deployment recipe for production use

## License

This project is released under the MIT License. See [LICENSE](LICENSE) for details.

The patient advice in [`src/backend/ingestion/source_packets/`](src/backend/ingestion/source_packets/) belongs to its publishers and keeps their terms.
