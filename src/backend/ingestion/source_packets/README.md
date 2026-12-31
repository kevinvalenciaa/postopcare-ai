# Source packets

Published patient advice the app may use, saved with its licence and dates. There is one file per surgery, named after its `id` in `core/surgeries/surgeries.json`: `knee_replacement.json` for `knee-replacement`. That list has the surgery's names. The files in `drug_labels/` have the same shape and are added to every surgery.

`ingestion/source_importer.py` reads these files and refuses any that break the rules below. `core/licences.py` lists the allowed licences and the credit each one needs.

**This text is not covered by the project's own licence.** Each source keeps its own, named in its `licence` field. Information from the NHS website is licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). AHRQ text is for non-commercial use in the United States. No publisher here has endorsed or reviewed this project.

## What a file holds

| Part | What it is |
| --- | --- |
| `sources` | Whole pages, one string per paragraph or bullet. For a booklet, only the pages we quote |
| `for_others`, on a source | Whole rows of its text that are only for patients who had another surgery, such as hip advice in a booklet on hips and knees. No line is drafted from them |
| `not_asked`, on a source | Whole sentences of its text, or whole rows if it may only be quoted, that say "not" or give a time and are no rule for this patient at home. No reviewer is asked about them. See below |
| `passages` | Exact text from one source. `topics` says where it belongs. `about` holds the words a US clinic would use for the same subject |
| `disagreements` | A question that two or more passages answer differently |
| `suggested_lines` | Lines the app can offer when a clinic's sheet lacks them |

If a draft has no line for a "do not" or a time on a page, [its reviewer is asked about it](../../../../docs/review.md#what-a-draft-leaves-out). `not_asked` lists the exceptions by reason:

| Reason | Such as |
| --- | --- |
| `other_surgery` | "return to normal physical activity after about a month", which is about open surgery |
| `before_surgery` | "not eating or drinking" |
| `in_hospital` | "Do NOT get up on your own the first time." |
| `no_rule` | "pain around the wound for a few days", or a "not" that forbids nothing |

If a reason isn't clear, leave the sentence out of the list. Then it is asked.

A suggested line:

```json
{
  "topic": "driving",
  "passage": "drive-when-you-can-brake",
  "wording": "Don’t drive until you can brake hard without any pain or discomfort.",
  "covered_by": [["brake", "brakes", "braking", "emergency stop"]]
}
```

- `wording` is our plain US English. `null` means the passage is used word for word. AHRQ text and drug labels must be.
- A drug label's line opens with the product, which the importer reads from the label itself: Acetaminophen 500 mg caplets: “do not take more than 6 caplets in 24 hours, unless directed by a doctor”. Don't write the opening in `wording`.
- `wording` has to be as strict as the passage, and right on any day the patient reads it. Count from the surgery ("2 weeks after surgery"), never from today ("in 2 weeks").
- Write a "don't" as one sentence, so the patient page can list the line under Avoid.
- A line must not raise a problem in `core/checks`. "Heavy" with no pounds does, and so does "fever" with no temperature. Reword the line, or leave it out if the source can't be reworded.
- Each topic a guide must cover needs a line, unless no source has a usable one or the sources contradict each other. `TOPICS_WITHOUT_A_LINE` in `tests/test_source_packets.py` lists the exceptions.
- `covered_by` holds groups of phrases. A sheet covers the line when one of its own lines has a phrase from every group. For a drug, one group must be its names. When unsure, make it harder to match: an extra offer costs the reviewer one click, but a missing one goes unseen.
- `option`, `action_level`, `first_day` and `last_day` mean the same as on `Statement` in `db/models.py`. Leave out the ones that don't apply.
- `option` is for a text that speaks only to patients with that one thing. If it names anyone else, as a warning for "age 60 or older" does, leave `option` out, so that everyone gets the line. `LINES_FOR_SOME` in `tests/test_source_packets.py` lists the lines that have one.
- Day 0 is the day of surgery. "For 24 hours" is days 0 to 1, and "after 24 hours" starts on day 2. "For 2 days" is days 0 to 1, and "after 2 days" starts on day 2. `core/guide_days.py` reads a clinic's lines the same way.

## Adding or updating a page

1. Read the site's current terms. If they have changed, update `core/licences.py` first.
2. Copy the text of the page, and leave out menus, images, videos and logos. Write bullets as `- ` and reference marks as ` [4]`. On a drug label, start a new string before each `•`.
3. Copy the dates from the page. If it gives only a month, use the first of that month. If it gives none, use `null`. For a drug label, `last_reviewed_on` is the label's own date.
4. List the rows that are only for patients who had another surgery in `for_others`, exactly as in `text`, with the `- ` of a bullet.
5. Read every other sentence with a "not" or a time. If it is surely no rule for this patient at home, put it in `not_asked`, exactly as in `text`, without the `- ` of a bullet.
6. If the page is in more than one file, update them all.
7. Run `pytest` in `src/backend`.
