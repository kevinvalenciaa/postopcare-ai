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

## Making one again

1. Start the app with a key and an empty database. Draft the guide from its published pages, on the page `/guides/new?surgery=knee-replacement`. Give `555-0100` and `555-0199` as the phone numbers.
2. Settle every problem, let the AI check run again after the last change, and confirm each topic after reading its lines beside their passages. Then approve.
3. Run `python -m ingestion.example_exporter <id>` in `src/backend`, with the `id` from the address of the review page.
4. Bring `sample_limits.json` up to date, and run `pytest tests/test_example_guides.py`.

A database that already has an example keeps the old one. Delete the database to get the new one.
