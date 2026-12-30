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

A "do not" or a time on the pages that no line has is asked about before approval ([docs/review.md](../../../../docs/review.md)). The answers in the examples follow three rules:

- **Added:** what a patient can act on, in the page's own words. For the knee that is short sitting and walking, chairs with arms, no high-impact sports for good, caffeine, sex, and manicures. For the gallbladder it is no long sitting and no soda. For both of them it is no driving while taking opioids. In all three it is "do only as much as you feel able to" and "do not drive to the emergency room".
- **Left out, because the guide has a stricter or clearer line:** normal activity "in about a week" and exercise "over the next 4 weeks" (gallbladder), stairs "in about a week", a cane "for several weeks", normal activities "within 3 to 6 weeks", and blood thinners with special socks (knee).
- **Left out, because the page gives no number:** taking the bandage off "a few days" after gallbladder surgery. The guide says to ask us instead.

These answers came after the AI check, which has not seen the lines they added, nor the ibuprofen allergy line under "Call 911". A copy of an example says how many lines that is, and can be checked again there.

## Making one again

1. Start the app with a key and an empty database. Draft the guide from its published pages, on the page `/guides/new?surgery=knee-replacement`. Give `555-0100` and `555-0199` as the phone numbers.
2. Settle every problem, answer what the draft left out, let the AI check run again after the last change, and confirm each topic after reading its lines beside their passages. Then approve.
3. Run `python -m ingestion.example_exporter <id>` in `src/backend`, with the `id` from the address of the review page.
4. Bring `sample_limits.json` up to date, and run `pytest tests/test_example_guides.py`.

A database that already has an example keeps the old one. Delete the database to get the new one.
