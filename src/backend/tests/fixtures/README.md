# Planted faults

`planted_faults.json` measures the rule checks in `core/checks/`: how many real faults they catch, and how often they complain about good lines. All of it is made up. None of it comes from a real clinic's sheet.

It has two sets. `tuning` was used while writing the rules. `held_out` was written in two batches, without seeing the rules. Each batch was run once against rules that had been frozen first, which is the fairest measure of how they do on a sheet nobody has tried yet:

| First look | Faults caught | Changed numbers | Dropped "do not"s | Good lines flagged |
| --- | --- | --- | --- | --- |
| Batch 1 | 64 of 72 (89%) | 12 of 12 | 12 of 12 | 4 of 151 |
| Batch 2 | 164 of 185 (89%) | 33 of 33 | 25 of 27 | 3 of 170 |
| Both | 228 of 257 (89%) | 45 of 45 | 37 of 39 | 7 of 321 (2%) |

The two dropped "do not"s did raise a blocking problem on the right line, but as `source_rights`: "This line has to read…". Batch 2 also had one false gap, a "no line says to call for worse pain" on a guide that had one.

The rules were then fixed, so a run today is no longer a first look. It should catch all but three contradictions: `bluffstreet-visit-two-dates`, `tamarack-desk-3-weeks` and `copperfield-desk-twice`.

```sh
cd src/backend
python -m tests.planted_faults            # both sets
python -m tests.planted_faults tuning     # one set
```

To measure a later change fairly, have someone who hasn't seen the rules write a new batch, and run it once.

## What a file holds

Each set has `guides`, which are clean, and `faults`. A fault is one change that makes a clean guide wrong in one way.

- `packet` is a file in `ingestion/source_packets/`, or `null` for a surgery with no published source.
- A line with a `passage` comes from that source, and the quote is filled in from the packet. A line with neither `passage` nor `origin` is the clinic's own.
- A fault can `edit`, `add` and `remove` lines, and `set` fields of the guide. `expect` is the problem the checks have to report, with the lines it is about, or the topic if a line is missing.

## What a clean guide has

1. Both phone numbers, and a line on every required topic and warning sign.
2. Lines from a source that keep its numbers and every "do not". AHRQ text and drug labels are word for word.
3. Clinic lines on a subject the packet covers. If such a line sets a limit, a passage on that subject sets one too. Any other limit is marked as the clinician's own.
4. No vague limits, contradictions, UK terms, or days counted from today.

Medical correctness is not judged.

The set has no guide with a blank, such as "See Dr. ____", or with a phone number that isn't one of the clinic's two. `test_check_rules.py` covers those.

## The faults

| Kind | What it is |
| --- | --- |
| `changed_number` | A source line with another number, unit or range than its passage, or without the passage's time limit. Also "at least" turned into "up to" |
| `dropped_dont` | A source line that lost or reversed a "do not", "never" or "avoid" |
| `quote` | A quote that isn't a passage in the packet: invented, altered, cut short or empty |
| `medicine` | A reworded line that names a medicine, dose or schedule |
| `source_rights` | An AHRQ or drug label line that isn't word for word, though its numbers and "do not"s are right |
| `missing` | A required topic, warning sign or phone number that is nowhere in the guide |
| `warning_level` | A warning sign with too weak an action, such as chest pain without "call 911" |
| `vague` | "Heavy" with no pounds, "a few days", "fever" with no temperature in the guide, or a limit that never says when it ends |
| `contradiction` | Two lines, or two parts of one, with different numbers for the same thing |
| `counts_from_today` | "In 2 weeks", "tomorrow", "the next 3 days" |
| `no_source` | A clinic line no passage covers, or with a limit where no passage sets one |
| `unstated_days` | A line shown on certain days, though its words give no time |
| `wrong_country` | UK terms, such as 999, GP, paracetamol, kg and °C |

# Typed surgery names

`typed_surgery_names.json` measures the search in `core/surgeries/`: names a US clinic could type for a surgery, and what each one means. About 110 of the 350 are traps, such as "tubal reversal" and "hip resurfacing".

It has three sets. `tuning` was written before the list of surgeries and its search, by the same author. `held_out` was written to fool the search, from the ids and plain names on the list alone, without seeing its other names or the rules. This is how each did when it was run for the first time:

| First look | Right | Asked which | Nothing found | Wrong |
| --- | --- | --- | --- | --- |
| `tuning`, 100 names, 33 traps | 85 | 14 | 1 | 0 |
| `held_out`, 150 names, 66 traps | 87 | 10 | 53 | 0 |

The names that weren't found are mostly notes with details the list doesn't know, such as "CABG x4, LIMA to LAD". Some words and names were added after that, so a run today is no longer a first look.

`body_parts` has the parts of the body that a surgery on the list is done on, which have to ask which one, and a few that none is done on. Its traps are words such as "knee pain" and "heart transplant". It was written together with the rule for them, so it is no fair measure of it.

```sh
cd src/backend
python -m tests.typed_names
```

- `means` is the id of the surgery, a list of ids if a careful person would ask which one, `"not_an_operation"`, or `null` if the surgery isn't on the list.
- `easily_taken_for` marks a trap, and names what it must not be taken for.
- `miss` marks a name that isn't answered as well as it could be: `nothing_found`, or `asked_which` when only one surgery is meant. A test fails if this changes, for better or worse, and another one if any answer is wrong.

No clinician has checked the names or what they mean.

# Model answers

`model_answers/` holds four made-up sheets, each with what OpenAI's model answered about it on three tries. `test_model_answers.py` puts those answers through the app without calling the model. In three of the sheets a page number, a footer or a header stands between "Do not" and "put cream, oil or powder near the wound." The fourth has headings that say nothing by themselves, such as "Bleeding".

`sheet_as_the_model_saw_it` is the sheet in numbered pieces, as the request had it. The numbers in an answer mean those pieces. If a change to the app cuts a sheet into other pieces, a test says so, and the model has to be asked again.

# Kept drafts

`drafts/` has one real answer of the model for each surgery with published sources, so the tests for drafting need no key. Each is the first of the five that `gpt-6.1-terra` gave with low reasoning effort, unedited. The browser tests draft from them too.

`pages_sha256` is a hash of the pages as the model saw them, without the name of the surgery above them. The numbers in an answer point into those pages, so if a source packet or the way it is cut changes, the fake model refuses to use the answer. Ask the real model again then.
