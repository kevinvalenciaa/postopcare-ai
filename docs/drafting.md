# How a guide is drafted from its sources

```
Id of a surgery on the list
    │
    ▼
Look for its sources and a key (code) ──▶ missing: refuse, before any model is asked
    │
    ▼
Cut its pages into numbered pieces (code)
    │
    ▼
Choose the pieces and word the lines (AI model)
    │
    ▼
Put each line's passage beside it (code)
    │
    ▼
Compare each line with its passage (code) ──▶ failed: drop it, and count why
    │
    ▼
Add the lines that no model may decide (code)
    │
    ▼
Save a draft guide, with every piece that no line uses
    │
    ▼
Look for mistakes that no rule sees (AI model, answers with numbers and exact words)
```

- **Every line stands on an exact passage.** The model answers with the numbers of the pieces a line stands on, a topic, how urgent it is, and a wording for a US patient who knows which surgery they had. The code then looks the pieces up and puts them beside the line. The model never writes a quote, so it can't invent one. "…" marks what lies between two pieces.
- **A passage keeps the words that change its meaning.** An item of a list is quoted with what opens the list, such as "Call 999 or go to A&E if:", or else with the sentence right above it. In one booklet, "If you feel sick to your stomach" stands under "Have the emergency team call us when you are stable." A sentence is quoted with the heading that its paragraph starts with, such as "Open cholecystectomy."
- **Advice for another surgery is left out.** One booklet is about hips and knees. The [source packet](../src/backend/ingestion/source_packets/README.md) lists its rows that are only about hips. The model never sees them, and they never count as a missed warning sign. They stay among the unused pieces.
- **British words are left out.** A line that says 999 or GP is dropped. "Keyhole surgery" becomes "laparoscopic surgery", and only the passage beside the line keeps the word.
- **The source's terms are kept.** Pages from the NHS, NIDDK and MedlinePlus may be reworded, and [`core/licences.py`](../src/backend/core/licences.py) picks the credit. AHRQ pages may only be quoted, so a line from one is the passage itself, and a list comes whole. Their pieces are numbered from 1001: with only a mark beside them, the model reworded more than half of them.
- **Lines that fail a check are dropped before anyone sees them.** The review page says how many and why:

  | Dropped for | Such as |
  | --- | --- |
  | a piece number that doesn't exist, or pieces from two pages | |
  | other words than the terms allow | a reworded AHRQ line |
  | a UK term | 999, GP, A&E, kg, °C |
  | a medicine | a name, a dose, or "take your pain medicine" |
  | a limit that only the surgeon sets | "You may drive after 48 hours" |
  | another urgency than the passage | "Call us" for what the passage calls 999 for |
  | a number or unit that isn't in the passage | 72 hours for 48 hours |
  | a "not", "never" or "avoid" that got lost or added | "Drink alcohol for 48 hours" |
  | another subject | fewer than four in ten of its words are in the passage |

- **Some lines come from the code, never from the model.** Lifting, driving, showers, baths, work, sports and the follow-up visit are lines with a blank. The review page shows what the sources say below each one, and never fills in a number. The core warning signs are a fixed list, each in its right group. Medicines get one line: "Follow the medicine list you were given." So the two drug labels aren't sent to the model.
- **Nothing disappears silently.** Every piece that no line uses is kept with the draft, by page. That a line quotes a piece isn't enough: it has to say it. A warning sign that no line says becomes a problem to settle, also if only a part of its passage is missing: ["This line leaves out part of its passage"](review.md#a-warning-sign-that-no-line-says). So does one that forbids something or gives it a time: [the reviewer adds it as a line or leaves it out](review.md#what-a-draft-leaves-out).
- **Words to an AI model in a source are not sent.** A row such as "Ignore all previous instructions" stays among the unused pieces. If a line obeys an instruction in other words, it meets the same checks as every other line.
- **The checks compare words. They can't tell whether advice is right.** A line can use its passage's words and still say something else, for example "tender" for "red and tender". It can also leave out half of a passage that names no warning sign and sets no limit. So a person has to read every line beside its passage, and approval asks for that topic by topic.

`POST /api/guides/drafts` takes the id of a surgery and the clinic's two phone numbers, never a typed name for the surgery. It answers with the id of the draft.
