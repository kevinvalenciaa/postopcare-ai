# Example guides

Three finished guides that the app adds to its database at every start: laparoscopic gallbladder removal, inguinal hernia repair and knee replacement. They need no key and no model.

**No clinician has reviewed them.** They have the state `demo`, are signed by the demo reviewer, and say so on screen and on paper.

| Example | Patient page | Review page |
| --- | --- | --- |
| Laparoscopic gallbladder removal | `/h/gallbladder-demo` | `/guides/gallbladder-demo/review` |
| Inguinal hernia repair | `/h/hernia-demo` | `/guides/hernia-demo/review` |
| Knee replacement | `/h/knee-demo` | `/guides/knee-demo/review` |

The addresses are in `db/example_addresses.py`, so a link or a printed QR code still opens the same example after the database is deleted. Nobody can change an example or close its link. "Change this guide" starts a copy with an address of its own.

## The files

- One file per example, named after the surgery's `id` in `core/surgeries/surgeries.json`. It has the lines, what the reviewer changed and decided, and what the AI check found. The text of the pages comes from `ingestion/source_packets`.
- `sample_limits.json` has every number that stands where a surgeon's own limit belongs, with the source and its exact words. They are sample values, not advice. If the sources differ, the stricter one counts, and `less_strict` has the others. If no source gives a number, the line has none, or it was left out.

`tests/test_example_guides.py` fails if a rule finds an open problem in an example, or if a sample limit isn't in its source word for word.

## What the drafts left out

A "do not" or a time on the pages that no line has is asked about before approval ([docs/review.md](../../../../docs/review.md)). The answers in the examples follow these rules:

- **Added:** what a patient can act on, in the page's own words. For the knee that is short sitting and walking, chairs with arms, caffeine, sex, and manicures. For the gallbladder it is no long sitting and no soda. For both of them it is no driving while taking opioids. In all three it is "do only as much as you feel able to" and "do not drive to the emergency room".
- **Left out, because the guide has a stricter or clearer line:** normal activity "in about a week" and exercise "over the next 4 weeks" (gallbladder), stairs "in about a week", a cane "for several weeks", normal activities "within 3 to 6 weeks", and blood thinners with special socks (knee).
- **Left out, because the page gives no number:** taking the bandage off "a few days" after gallbladder surgery. The guide says to ask us instead.

Some lines are the reviewer's own, without a source or a credit: they were settled before a changed line kept the credit of its page. So they say what the page says in other words, above all what is from AHRQ, whose terms allow only whole passages. A test fails if such a line has more than six words in a row from a page that may only be quoted.

- **Hernia:** every sign of a stuck hernia that the page lists, in one line. This line, and those on the wound, bruises, shoulder pain and bad pain, still repeat the NHS and NIDDK pages, which may be reworded.
- **Knee:** no high-impact sports for good, no running until we say it's OK, and asking us when low-impact activities are all right. The page says the same, but its terms allow only whole passages, and with those both "don'ts" would stand under "Do".

Two questions about [warning signs that no line says](../../../../docs/review.md#a-warning-sign-that-no-line-says) are answered with "not needed", because the guide says the same in other words:

| Guide | What the page says | What the guide says |
| --- | --- | --- |
| Gallbladder | "severe or worsening pain that does not go away" | Pain that gets worse, pain that the medicine doesn't control, and very bad belly pain for more than 1 or 2 hours |
| Gallbladder | "If you feel sick to your stomach" | If you continue to feel sick to your stomach |

A third is answered with "not needed" although no line says it: the gallbladder page ends its reasons for 911 with "If you have any other severe problems". The guide names its reasons instead: chest pain, trouble breathing and a very fast heartbeat.

## What the AI check found

It has read every line of all three guides as they are now. It found seven things and no line had to change. Each was kept as it is:

| Guide | The line | What it asks | Why it stays |
| --- | --- | --- | --- |
| Gallbladder | "Your stitches need to come out at a follow-up visit." | The page says "You'll be told if you need" one. | The line is marked for patients with stitches to take out. |
| Gallbladder | "Do NOT sit for long periods of time." | How long? | The page doesn't say. |
| Hernia | "Try to eat a healthy diet, and quit smoking if you smoke." | Does "try to" go with quitting too? | The words are the page's own, with one comma more. |
| Knee | "Do not stand for long periods of time" | How long? | The page doesn't say. |
| Knee | "Do not drive to the emergency room." | Does it belong under "Avoid"? | It is about an emergency, so it stands with the reasons to call 911. |
| Knee | "sit for short periods of time and walk for short periods of time" | How long? | The page doesn't say. |
| Knee | "Only drink a little coffee, tea or soda during the day." | How much? | The page doesn't say. |

A number that no page gives is for the surgeon to add. The examples don't make one up.

## Making one again

1. Start the app with a key and an empty database. Draft the guide from its published pages, on the page `/guides/new?surgery=knee-replacement`. Give `555-0100` and `555-0199` as the phone numbers.
2. Settle every problem, answer what the draft left out, let the AI check run again after the last change, and confirm each topic after reading its lines beside their passages. Then approve.
3. Run `python -m ingestion.example_exporter <id>` in `src/backend`, with the `id` from the address of the review page.
4. Bring `sample_limits.json` up to date, and run `pytest tests/test_example_guides.py`.

The next start of the app puts the new example into every database that has an older one. See [After an update](../../../../docs/running.md#after-an-update). The name of its operation is the only thing that can't change this way, because the database keeps the name a guide was published with.
