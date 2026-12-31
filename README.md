# PostOpCare AI

> A prototype that turns the recovery sheet a clinic already has into a guide its patients can use.

It starts with one question: what surgery did the patient have? A clinic pastes its sheet, for any surgery, and sees what is missing, vague, contradictory or without a published source. For three surgeries, a clinic without a sheet can start from a draft of published pages instead. A clinician settles each problem, sets the limits and approves the guide. Staff can fit it to one patient in a few taps. Patients then get it on paper, or open it by QR code or link. The checks compare wording and numbers, first with rules and then with an AI model. They don't judge medical advice, and they can miss things.

**This is a demo clinic. Don't use it for real patients.** There is no sign-in.

## Try it

1. Follow [Getting started](#getting-started). You don't need any API key.
2. Open `http://localhost:3000` and click **Try the sample sheet**. A slim bar at the top of each page leads you through six steps. Close it if you'd rather look around by yourself.
3. You get a gallbladder surgery sheet with four problems: one missing line, one contradiction, one vague limit and one rule that no source covers. Settle each one. No AI model is used.
4. Add or skip the suggested lines. You can also leave them. Add some below "For some patients only" to try step 6.
5. Click **Approve**. From here on, nobody can change this version.
6. Click **Fit to a patient** and tap what applies. **Hand over this copy** shows its QR code, the print button and the link.
7. Click **Open the patient page**. Your answers are on the page and on its printout.

To see finished guides, search for "lap chole", "inguinal hernia repair" or "knee replacement" and click **Open the guide**. They are examples that come with the app. **See how it was checked** shows what was changed and kept in each.

To see the other two ways to start, add an OpenAI key. Type "lap chole" and click **Start your own guide** to get a draft from published pages. Or type "carpal tunnel release" and click **Paste your sheet**. Without a key, the start page says that both are off, and the search still answers.

## What works today

- **Start page** at `/`: type what surgery the patient had, and get the next step. See [How a surgery is found](#how-a-surgery-is-found). You can also go straight to your own sheet, or try the sample sheet.
- **Source page** at `/guides/new`: confirm the surgery, choose between your own sheet and published pages, and give both phone numbers. It lists every published page before anything is written, with its publisher, date, licence and link, and says if one is past its review date. Paste a standard sheet, not one filled in for a patient.
- **Fit to the patient** at `/guides/{id}/fit`: tap what an approved guide should say for one patient, and see which lines that changes. See [How a guide is fitted and handed over](#how-a-guide-is-fitted-and-handed-over).
- **Hand over** at `/guides/{id}/hand-over`: print the copy, let the patient scan its QR code or copy its link, and ask three questions that show whether the patient understood.
- **Guides made on this computer:** the start page lists the last ten, with their day and "Draft" or "Approved" as this browser last saw it. The list is kept in the browser only, and a guide can be taken off it. There is no sign-in, so the API never lists guides.
- **Review page** at `/guides/{id}/review`: settle the problems, change any line, say which patients a line is for, add suggested lines and approve the guide.
- **One list of surgeries:** 65 operations that are common in the US, each with the plain name that US hospitals use, medical names and short forms. The app finds a surgery by any of them. See [How a surgery is found](#how-a-surgery-is-found).
- **Published sources for three surgeries:** inguinal hernia repair, laparoscopic gallbladder removal and knee replacement. Any name that finds one of them finds its sources too, such as "TKR", "lap chole" or "Right total knee replacement (TKR)". The source page and the review page say which sources the sheet is compared with. A sheet for another surgery is still checked for what is missing, vague or contradictory, but there is no source to compare it with, and no suggested line.
- **Three finished example guides,** one for each of those surgeries, at addresses that never change. The app adds them at every start. They were drafted by the AI model and settled on the review page, with sample values in place of a surgeon's limits. No clinician has reviewed them. Nobody can change them: **Change this guide** starts a copy with an address of its own. See [`src/backend/demo/examples`](src/backend/demo/examples/README.md).
- **A draft from those sources,** for a clinic without a sheet. See [How a guide is drafted from its sources](#how-a-guide-is-drafted-from-its-sources).
- **Patient page** at `/h/{slug}`: advice for the day, what still has to wait, whom to call, the full guide, and a printout with a QR code. It opens approved guides only.

Every guide approved here is a demo. It is signed "Demo reviewer", and the patient page says that no clinician reviewed it.

## How a surgery is found

The list is one file, [`src/backend/core/surgeries/surgeries.json`](src/backend/core/surgeries/surgeries.json). The start page, the published sources, the PubMed search and the API all read it. `POST /api/surgeries/search` has six answers for a typed name, and the start page gives each its next step:

| Result | Meaning | Next step | Example |
| --- | --- | --- | --- |
| `ready` | There is a finished guide | Open the guide. An example also leads to its review page and to a guide of your own | "lap chole", "TKR" |
| `can_be_drafted` | Published sources are loaded, but there is no finished guide | Start this guide | none now: each has an example |
| `needs_your_sheet` | An operation on the list, without sources | Paste your sheet, with the surgery filled in | "carpal tunnel release" |
| `not_an_operation` | Treated without an operation, so nothing is offered | None | "concussion" |
| `ask_which` | The name could mean the surgeries it offers, or one that isn't listed | "Which one was it?", then the step for that choice | "hernia repair", "knee" |
| `unknown` | Not on the list | Check the spelling, or paste your sheet under the name as typed | "hip resurfacing" |

- **Every word has to fit.** Capitals, word order, plurals, the side and words such as "patient" or "elective" don't count. Any other word that isn't part of a listed name means that nothing is found. "Revision knee replacement" is not a knee replacement, and the wrong surgery would mean the wrong advice.
- **Small misspellings are forgiven,** such as "galbladder removal". A word is never corrected if it is short, starts with another letter, or ends like another kind of operation: a "laminotomy" is no misspelled "laminectomy".
- **An unclear name always asks,** even if only one surgery on the list fits. "Gallbladder removal" can be laparoscopic or open, and the recovery differs.
- **A body part alone asks too.** "Hip", "both knees" or "gallbladder" offers every surgery on the list that is done there. A body part without one, such as "elbow", is not on the list.
- **"Ready" needs a guide that a clinician on record approved,** or an example that ships with the app. An approved guide comes first. A guide approved on the review page is a demo, so it never counts.
- **A guide is linked to its surgery on the list,** which also gives it its name. If the clinic typed another name for it, such as "Knee arthroplasty", it can put that one on the guide of its own sheet instead. If the name is unclear or not on the list, the guide has no link and works the same without sources.
- **A typed name stays out of addresses,** because addresses end up in logs. The source page gets the id of a listed surgery in its address. Any other name waits in the browser tab.

To add a surgery or a name, edit the file. `core/surgeries/catalog.py` explains its parts, and the tests refuse a name with two meanings. The plain names follow [MedlinePlus](https://medlineplus.gov/encyclopedia.html) and US hospitals. A plain name can change, but the older one stays findable and the id never changes, so `keyhole-gallbladder-removal` is still the id of "Laparoscopic gallbladder removal". Saved guides keep the name they have.

## How a pasted sheet is handled

```
Pasted text
    │
    ▼
Look for patient details ──▶ found: show them, and send and save nothing
    │
    ▼
Is this a recovery sheet at all? (AI model) ──▶ surely not: say so, and save nothing
    │
    ▼
Split into numbered pieces (code)
    │
    ▼
Sort the pieces into lines (AI model, answers with numbers and labels)
    │
    ▼
Join the pieces into lines (code) ──▶ parts in no line are listed on the page
    │
    ▼
Save a draft guide (SQLite)
    │
    ▼
Look for mistakes that no rule sees (AI model, answers with numbers and exact words)
    │
    ▼
Find the problems (code), and add what the model found
```

- **A text that is no recovery sheet is noticed before it is sorted.** The model says whether it is a recovery sheet, surely something else, such as a recipe or a bill, or unclear. Only "surely something else" stops it, and **Use it anyway** goes on. If the model is unsure, fails or takes more than 10 seconds, the text is sorted as usual, so this never keeps a sheet out.
- **The model never writes text.** It gets numbered pieces of the sheet and answers with numbers and labels, so every line starts out in the clinic's own words. If its answer would split a list from the words that introduce it, such as "Do not:", the code keeps them together.
- **Only the sheet's own words can file a line under "Call 911" or give it days.** The code reads "call 911" and "for 2 weeks" from the line. The model can't set either. If it says that a line is about getting help, the line is at least under "Call us".
- **Any doubt puts a line on "Get help".** A line that names emergency care goes under "Call 911", unless it surely sends nobody there, such as "Do not call 911 for refills". A reason to get help beside someone who can give it goes under "Call us", such as "Give us a ring if your bandage gets soaked". So does what is under "Warning signs" or "When to get help". No rule knows every wording: "You need an X-ray that day if you can't bear weight" is there only if the model or the reviewer says so.
- **The reviewer can move a line that is on "Get help" by mistake.** The app only insists if the words clearly send the patient for help, such as "Go to the emergency room if you faint" or "Call us if your cut opens".
- **A line ends only when it is surely one rule with one time, about an activity the app knows.** "Do not drive for 1 week" ends after a week. The app has a list of such activities, from driving and lifting to showers, food, the bandage and the sling, and of the words that go with them. With any other word, the line shows every day. So "Continue Brilinta for 4 weeks" stays, although no list of medicines has every name. A line filed under "Medicines" never ends either.
- **A time that isn't clear gives no end.** "Do not drive for 1 week or while taking narcotics" shows every day, and so does "for 4 more weeks", which doesn't count from the surgery. "Leave each bandage on for 3 days" holds again after every change, so it has no end either. Too long is a nuisance, and too short can hurt someone.
- **A line starts later only when it has nothing to say before that.** "You may: Drive after 1 week" and "You may drive 1 week after surgery" wait under "Not yet". "Shower after 2 days, but never scrub the cut" shows every day, and so does "Rest 2 days after surgery", which means "for 2 days". "You may still have swelling after 6 weeks" says what to expect, so it never waits. A line about a medicine waits only if it says to start it or go back to it after a number of days or weeks.
- **Hours are shown in the line's own words.** A line for "24 hours" shows on the day of surgery and the next day. One for "after 24 hours" starts the day after that, when the time is over for everyone. Neither gets a label with days, because its words are more exact.
- **A table is only taken apart where its columns are sure.** Under "Do" and "Don't", a tab between the cells or a ✓ or ✗ on every item shows where each item belongs. Any other table goes row by row only if every row reads right on its own, such as "Shower: After 2 days", a visit with its time, or a medicine with its doses: "Ibuprofen: 600 mg (Morning), 600 mg (Night)". If the code isn't sure of that, the whole table stays in one line, with a problem that asks the clinician to write it out. "Drive, 2 weeks" is such a case, because it can mean from then on or until then.
- **What the code isn't sure about becomes a problem, not a "do".** "Drive" below "Common mistakes" is no advice. So a heading that isn't surely about what to do keeps its items in one line, and the clinician writes out what it means. Driving, lifting and other things that patients are often told not to do yet need a heading that clearly allows them. The same goes for "Driving: 2 weeks", which can mean until then or from then on, and for a "✗" or a "No" on a row of its own that could belong to the row above it or below it. The code only goes by words, so it can be sure and still be wrong about a wording nobody thought of. The clinician has to read every line.
- **A page break doesn't cut a sentence in two.** A sheet copied from a PDF can have "Do not", a page number and then "put cream near the wound." The code takes out the page numbers, notices such as "Please turn over", and what a page repeats at its top or bottom, and puts the sentence back together before the model sees it. A number at the start of a row goes back too: "You may drive after week" and "6. Shower daily." give "You may drive after week 6.", unless the "6." goes on with a list. If it can't tell whether a row between the two halves belongs to the page, they stay in one line, as a problem to settle. So is any line that stops in the middle of a "don't", such as "Never take". A page break doesn't end a list of "don'ts" either: "Swim" at the top of page 2 still belongs to "Do not:" on page 1.
- **A heading alone is no line.** If the model leaves out "Driving" or "EMERGENCIES", it stays out. If it leaves out words that say what to do, such as "No driving" or "Clear liquids only", they become a line anyway.
- **A warning sign is no page header.** What comes back beside the page numbers goes, such as the clinic's name, a phone line or a date. A row stays if it says what to do or not to do, names a symptom, or can be an item of the list above it. The start and the end of the text don't count as page edges, because a list can stand there too. If the code still takes a row out that may be a warning or a limit, such as "Fall Risk", the review page asks whether patients need it.
- **No words disappear.** Any words of the sheet that are in no line are listed under "Left out of the guide", page numbers too. What only the layout said, such as colors or merged cells, isn't read.
- **A lost "not" or number is a problem, not only an entry in that list.** After the sorting, a rule compares the pasted text with the guide and knows nothing about how the sheet was read. Every "not", "never", "avoid", "until" and the like, and every number, has to be in a line. So "Try not to" can't vanish between two pages, and neither can the "6." below "You may drive after week". Two halves of a sentence have to be in the same line, and what stands below "Avoid:" has to say so. The problem shows the rows of the sheet. Page numbers, dates, form numbers and the numbers of a list may go. So may words that a reviewer changed or deleted. The rule only compares words, so it doesn't notice a don't that stayed in one line with something that doesn't belong to it.
- **A heading that says when, in which case or for whom stays with its rows.** "Take a bath" below "Six weeks after surgery", "If you have a drain" or "For your family" is wrong without it. The code puts such a heading in front of each row, or keeps the heading and its rows in one line. A second rule then compares the pasted text with the guide: a row whose line lost its heading becomes a problem that shows both. That rule doesn't need to know the heading. Only one whose every word is known to limit nothing, such as "Bathing" or "Activity", may stay behind, so "Dry socket" and "Grandparents" raise a problem too. "Today" isn't put in front of a row, because patients read the guide on other days: the rule asks unless the row has an end of its own. The rule can miss an unusual heading that only its place on the page gives away, such as a plain row in a list without bullets, or an operation right below the title of the sheet.
- **A line that opens with exactly one condition is only for those patients,** such as "If you have a drain, empty it twice a day." or "Empty it twice a day" below "If you have a drain:". The five conditions are a drain, stitches to take out, a blood thinner, an opioid and acetaminophen. The review page marks the line, and [the guide can then be fitted](#how-a-guide-is-fitted-and-handed-over) without it. The code decides this from the sheet's words and layout, never the model.
- **A list for some patients ends at the first doubt.** After an empty line, a page break, other bullets or numbers that start again, nobody can tell whether "If you have a drain:" still counts. So that row and every one after it stay for everyone in their own words, and a problem asks the clinician about them. "Do not:" is different: its list goes on after a gap, because "Swim" alone would allow it.
- **A finished rule is no heading.** "If you take a blood thinner, call us" says everything itself, even without a full stop. It becomes a line of its own, and the rows below it stay for everyone. That goes for calls for help and for plain care, such as "keep it dry". A heading can have a verb too, as in "If you take a blood thinner, some pills are not safe" or "…, follow these steps". So below any other words the rows stay with their heading, or the review page asks.
- **A sign below such a rule is a question.** "If you have a fever, call 911" is finished without the "Pus" below it, so "Pus" becomes a line that doesn't say to call. A rule on the review page asks whether it belongs to the one above. It leaves out what surely is advice, such as "Do not drink alcohol", and asks about anything else, "Small meals" too. Filing the line under the same action, or a more urgent one, settles it.
- **Several bullets in one row are for everyone.** "► If you have a drain, keep it dry ► No tub baths" may be two rows of a list. Any sign that isn't plain punctuation, such as "►", "|" or "/", leaves the line for everyone.
- **Anything less clear stays for everyone,** because a line that is left out by mistake can hurt someone. That covers "If you have a drain or a catheter", "Unless you have a drain", "If your drain was removed", a line that goes on with something else, such as "empty it daily and walk every day", and "If you have stitches", because some stitches dissolve. The reviewer can still mark such a line.
- **Patient details stop the request.** The API looks at everything that is pasted or typed for emails, dates, record numbers and labels such as "Patient name:". Someone has to remove them, or confirm that those exact details aren't about a patient. A name with no label isn't found.
- **A failure saves nothing.** The model gets two minutes to sort the sheet. After that, or after any other failure, everything typed stays in the form, with the reason and a "Try again" button. Only a failed [AI check](#how-ai-checks-a-guide) doesn't count: the guide opens without it.
- **The pasted text is never written to a log.**

## How a guide is drafted from its sources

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
- **Advice for another surgery is left out.** One booklet is about hips and knees. The [source packet](src/backend/ingestion/source_packets/README.md) lists its rows that are only about hips. The model never sees them, and they never count as a missed warning sign. They stay among the unused pieces.
- **British words are left out.** A line that says 999 or GP is dropped. "Keyhole surgery" becomes "laparoscopic surgery", and only the passage beside the line keeps the word.
- **The source's terms are kept.** Pages from the NHS, NIDDK and MedlinePlus may be reworded, and [`core/licences.py`](src/backend/core/licences.py) picks the credit. AHRQ pages may only be quoted, so a line from one is the passage itself, and a list comes whole. Their pieces are numbered from 1001: with only a mark beside them, the model reworded more than half of them.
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
- **Nothing disappears silently.** Every piece that no line uses is kept with the draft, by page. A piece that names a warning sign, and that no line covers, becomes a problem to settle.
- **Words to an AI model in a source are not sent.** A row such as "Ignore all previous instructions" stays among the unused pieces. If a line obeys an instruction in other words, it meets the same checks as every other line.
- **The checks compare words. They can't tell whether advice is right.** A line can use its passage's words and still say something else, for example "tender" for "red and tender". It can also leave out half of a passage. So a person has to read every line beside its passage, and approval asks for that topic by topic.

`POST /api/guides/drafts` takes the id of a surgery and the clinic's two phone numbers, never a typed name for the surgery. It answers with the id of the draft.

## How AI checks a guide

The rules in code are good with numbers and known words. They don't see that "Quit smoking" isn't what "Try to quit smoking" says, that "Keep the cut dry for 2 days" and "Shower the morning after surgery" don't go together, or that "Don't overdo it" is no limit. So an AI model checks each new guide, right after it is saved.

- **It compares what patients will read with what it is based on.** The model gets every line under the heading that patients see, such as "Do", "Avoid" or "Call us". Beside it is the passage it was drafted from, or the pasted sheet. A line that the clinician wrote has no basis, but it can still be vague or contradict another line.
- **It can report five kinds of mistakes:** a line means something else than its basis, says only a part of it, stands under the wrong heading for getting help, contradicts another line, or sets a limit or names a warning sign that is too vague to follow.
- **It writes nothing that anyone reads.** It answers with line numbers, a kind from that list and the exact words it means. The code looks for those words in the line and in its basis, drops the finding if they aren't there, and writes the message.
- **A finding is a problem like any other,** marked "Found by AI". It shows the line and its basis beside each other, with the words marked. The clinician changes the line or keeps it. What a rule has already found isn't said twice, but a rule only hides a finding about the very words that the rule means. A rule about a number only hides a finding if the number is all that is different.
- **A finding only holds for the line and the basis that were checked.** Once either is another one, the finding is gone, and the page counts the line as not checked by AI. **Check again** sends the guide once more. It adds to what was found before, because the model can miss a mistake that it saw the first time. A finding that was kept stays settled, unless the model now says more about the same words.
- **It is asked twice at the same time.** Each answer has a few mistakes that the other missed, so the findings of both count. One is left out only if another one says all of it. If only one of them can be used, that one is enough. An answer that skips a line can't be used, so "AI checked every line" is always true.
- **It never stands in the way.** The model gets 45 seconds. If it is too slow, fails or there is no key, the guide opens anyway, and the page says that the check didn't run. What the rules find has to be settled either way.
- **The sample sheet isn't checked** unless someone clicks **Check with AI**, so it needs no key.
- **An instruction in a sheet or a page is only text to compare.** The model is told so before and after the texts. If it obeyed one anyway, it could at most hide or add findings. It can't change a line.
- **The approved version keeps which model and which prompt checked it,** and what they found.
- **It compares texts, and doesn't judge advice.** It misses mistakes, and it reports lines that are fine. A person still has to read every line.

We measured two things. On six made-up guides with ten mistakes each, whose author had seen neither the rules nor the prompt, the rules alone caught 12 of the 60 mistakes, and the rules and the AI together 55. On 35 guides like those the app really makes, the AI gave 34 findings: 27 were right and 7 were false alarms, never more than one in a guide. Another model caught 58 of the 60, but gave up to nine false alarms in one guide. That teaches people to click findings away. [How we measure it](src/backend/tests/evals/README.md) has every number, the misses, and the command to run it again.

## How a guide is reviewed and approved

1. **Settle the problems,** from the rules and from [the AI check](#how-ai-checks-a-guide). One is open at a time, the riskiest first, with what published sources say below it. A vague limit has empty number boxes: the app puts the number into the line's own words and shows the finished line before saving. It never proposes a number. The checks are wrong now and then, so most problems can also be kept as they are. A missing phone number, a blank, a table, a line that mixes what to do with what not to do or doesn't show which it is, and a line that its source's terms don't allow need a change.
2. **Change the sheet.** Any line can be edited, deleted or added. A line with new words becomes the clinician's own and no longer credits its old source. The days a line shows on come from its words, such as "for 2 weeks". So does the least urgent group it can go in: a line that says to call 911 is always under "Call 911". **Who it is for** says whether a line is for everyone or only for some patients, such as those with a drain. Until the clinician chooses, a line's own first words decide, as [in a pasted sheet](#how-a-pasted-sheet-is-handled). A choice that differs from the words stays when they change later. A line for some patients covers nothing for the others: if it is the only one on driving, a line on driving is still missing.
3. **Answer the suggested lines.** These come from published sources, for what the sheet doesn't cover. Each needs its own yes. One that nobody answers stays out, and doesn't block approval.
4. **Approve.** The button stays locked while a problem is open. The API runs the checks again and refuses if one is, or if the guide has changed since the page loaded, such as in another tab. The page also stops if a form still has text that isn't saved.

A guide drafted from its sources needs one step more. A pasted sheet is the clinic's own text, but nobody has read a draft before. So its page goes topic by topic, and nobody has to go through a topic twice:

- **What is open on the topic comes first,** such as a limit to fill in or a warning sign that no line has.
- **Every line has its passage and credit right below it.** A reworded line also shows the credit that patients see for it. A line from the app's own list says that it has no source.
- **One confirmation ends the topic,** such as "These 4 lines say what their sources say". A line that the clinician writes or changes is their own and needs none. A line that comes back or moves to another topic needs a new one. The page and the API both refuse to approve the guide until every topic is confirmed.

The top of the page says how many pages the draft comes from, whether anyone has checked it, and how many lines were dropped and why. What no line uses is listed by page, closed at first. The patient page and the printout say that AI helped to write the guide from the sources listed.

Every change is listed with the old wording or whom the line was for, and can be undone until the guide is approved.

An approved version is locked for good: the database refuses any change to it. **Change this guide** starts a new draft from it. Patients keep seeing the old version until the new one is approved. The clinician can then also close the older links. A closed link tells patients to call the clinic, at the numbers of the newest approved version.

## How a guide is fitted and handed over

A clinician approves one guide for each surgery, but patients differ. A line can be for some patients only: those with a drain, those with stitches to take out, or those who take a blood thinner, an opioid or acetaminophen. Suggested lines can be marked like this, and so can any line of the clinic's own sheet. The guide shows such a line to everyone, with its condition in front, such as "If you have stitches to remove:". Staff can fit the guide to one patient first:

| Staff say | The line |
| --- | --- |
| It applies | shows without its condition |
| It doesn't apply | is left out |
| Nothing | shows with its condition, as before |

- **The condition is never said twice.** If a line's own words already name the condition, such as "If you have a drain, empty it twice a day.", the app puts nothing in front. The app never takes words out of a line either, so this one reads the same in the copy for a patient with a drain.
- **Taps only.** There are three questions: what the patient goes home with, which medicines they take, and who will read the guide. No field takes text, so nobody can type a name.
- **A choice only switches approved lines on or off.** No AI model is asked, and nothing is written. A choice without a line of its own is grey and says so. None of our sources has a line only for patients with a drain or with an opioid, so these two need a line in the clinic's own words. What a guide says about them in lines for everyone, everyone sees. A source's text that names other patients too, such as the stomach bleeding warning for ibuprofen, is for everyone.
- **A question nobody answered hides nothing.** Tapping one choice answers its whole question: what isn't tapped then doesn't apply. The page lists every line that this adds, leaves out or keeps, before anything is handed over. If another version is approved in the meantime, the page asks staff to open that one and choose again.
- **"Someone who helps them" changes the title,** such as "Caring for someone after Knee replacement". The lines stay the same.
- **The follow-up visit is the guide's own line.** Another time would be a text that nobody approved.

Handing over comes next:

- **Paper, QR code and link lead to the same copy.** The print button prints the patient page of that copy, so the phone shows what the paper says.
- **The link has a short code,** such as `?c=d2f2d2v5`, and doesn't say what someone has or takes. It is a hash of the choices and of the guide's version. Nothing about a patient is saved. The code doesn't hide the choices from someone with the link, who can open the page and read it.
- **A code that the app doesn't know shows every line.** This covers a damaged link, a code of another version, and one from before the list of choices changed. On the staff's screens, a notice says so too. A link without a code works as it always did.
- **Three questions to ask the patient:** "What would make you call us?", "What would make you call 911?" and "What can't you do this week?" Below each one, staff can open what this copy says. For the last one, these are the lines with a "don't" and what still has to wait.
- **The app never sends anything to a patient.** Staff hand over the paper, show the QR code or pass on the link.

## Tech stack

**Frontend**
- Next.js 16 (App Router) and React 19
- TypeScript, Tailwind CSS v4, shadcn/ui, lucide-react
- Server-rendered patient page

**Backend**
- FastAPI and Pydantic v2
- SQLAlchemy 2.0 with SQLite for guides, and Alembic for migrations
- OpenAI client to recognize and sort a pasted sheet, to draft from published pages and to check a guide
- `qrcode` for the code on the printed guide, `nanoid` for slugs

## Getting started

### Prerequisites

- Node.js 20+ and npm
- Python 3.11+
- Optionally, an OpenAI API key, to paste your own sheet or draft a guide

### 1. Clone and install

```bash
git clone https://github.com/kevinvalenciaa/postopcare-ai.git
cd postopcare-ai
npm install
```

### 2. Configure environment

The sample sheet works without this step. To paste your own sheet or draft a guide, copy the backend env template and set `OPENAI_API_KEY`:

```bash
cp src/backend/.env.example src/backend/.env
```

The backend reads these variables:

| Variable | Required | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | only to paste a sheet, draft a guide or check one with AI | Recognizes a pasted sheet and sorts it into lines, drafts lines from published pages, and checks the lines. Without it, all of these are off, and the start page says so |
| `OPENAI_MODEL` | no | One model for all of these. Without it, `gpt-6-luna` recognizes and sorts a sheet, and `gpt-6.1-terra` drafts a guide and checks one |
| `DATABASE_URL` | no | Defaults to `sqlite:///./postopcare.db` |
| `PUBLIC_BASE_URL` | no | Used to build the patient link on the printed guide and its QR code. Defaults to `http://localhost:3000`, which a phone can't open: see [Open a guide on a phone](#open-a-guide-on-a-phone) |
| `PUBMED_API_KEY` | no | Higher PubMed rate limit |

The frontend reads `NEXT_PUBLIC_API_URL`, which defaults to `http://localhost:8000`.

### 3. Run the backend

```bash
cd src/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`. Hit `GET /api/health` to confirm.

### 4. Run the frontend

In a second terminal, from the repo root:

```bash
npm run dev
```

Open `http://localhost:3000` and type a surgery, or click **Try the sample sheet**.

### Open a guide on a phone

By default, the QR code on a printed guide holds `http://localhost:3000/h/...`. On a phone, `localhost` is the phone itself, so the code opens nothing. To try it, the phone has to be on the same Wi-Fi as your computer.

1. Find your computer's address on that network: `ipconfig getifaddr en0` on a Mac, or `hostname -I` on Linux. The next step uses `192.168.1.20` as an example.
2. Start the backend with that address, from `src/backend` with the venv active:

   ```bash
   PUBLIC_BASE_URL=http://192.168.1.20:3000 uvicorn api.main:app --reload --port 8000
   ```

3. Start the frontend from the repo root, with `npm run dev` or with `npm run build && npm run start`. If the computer has changed networks, restart it: in development, Next.js only serves the addresses that the computer had at the start. If a firewall asks, allow incoming connections for Node.
4. On the computer, approve a guide at `http://localhost:3000`, open its patient page and click **Print**. Scan the code from the preview or from paper. Guides that you approved before get the new address too.

Only patient pages work on the phone. The other pages need `localhost`, because the API accepts browser calls from the same machine only.

### Sort a sheet from the command line

This sends a text file to OpenAI with your own key and prints the lines. It saves nothing. From `src/backend` with the venv active:

```bash
python -m core.sheets my_sheet.txt
```

### Draft a guide from the command line

The start page does this too. With a key and the backend running, it drafts a guide for one of the three surgeries with sources: `inguinal-hernia-repair`, `keyhole-gallbladder-removal` or `knee-replacement`. With its AI check, it takes about 20 seconds and costs about 3 cents. `daytimePhone` and `afterHoursPhone` can be added.

```bash
curl -X POST http://localhost:8000/api/guides/drafts \
  -H 'Content-Type: application/json' -d '{"surgeryId": "knee-replacement"}'
```

Open `http://localhost:3000/guides/{id}/review` with the `id` from the answer.

### Find papers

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

How well the AI check finds mistakes is measured by hand, with a key: see [`tests/evals`](src/backend/tests/evals/README.md).

Lint and browser tests, from the repo root with the same venv active:

```bash
npm run lint
npx playwright install chromium
npm run test:e2e
```

The browser tests start the API and the frontend themselves, so stop your own first: ports 3000 and 8000 have to be free.

## API reference

All endpoints are JSON unless noted.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Shows that the API is running. |
| `GET` | `/api/guides/options` | Whether a model can be asked, so that drafting and pasting are on, and the longest sheet. |
| `POST` | `/api/guides/sample` | Save the sample sheet as a draft guide. Uses no model. |
| `POST` | `/api/guides` | Sort a pasted sheet into a draft guide, and check it with AI. Answers 409 with a list if the text may hold patient details, and 409 with `isNoRecoverySheet` if it is surely no recovery sheet. |
| `POST` | `/api/guides/drafts` | Draft a guide from the published pages on a surgery, given its id and the clinic's phone numbers, and check it with AI. Answers 404 if the surgery isn't on the list, 409 if it has no sources or a phone number may be a patient detail, and 503 without a key, before any model is asked. |
| `GET` | `/api/guides/{id}/review` | A draft with its open problems, suggested lines and changes, or the approved version. |
| `PUT` | `/api/guides/{id}/phones` | Set both phone numbers. |
| `POST` | `/api/guides/{id}/lines` | Add a line. Without an `audience`, its first words decide whom it is for. |
| `PUT` | `/api/guides/{id}/lines` | Change the words, topic, group or audience of one or more lines. |
| `DELETE` | `/api/guides/{id}/lines/{line}` | Delete a line. |
| `POST` | `/api/guides/{id}/problems/keep` | Settle a problem without a change. |
| `POST` | `/api/guides/{id}/suggestions/add` | Add a suggested line. |
| `POST` | `/api/guides/{id}/suggestions/skip` | Skip a suggested line. |
| `POST` | `/api/guides/{id}/topics/confirm` | Confirm that the drafted lines on a topic say what their sources say. |
| `DELETE` | `/api/guides/{id}/edits/{edit}` | Undo a change to a line. |
| `DELETE` | `/api/guides/{id}/decisions/{decision}` | Undo a problem kept, a line skipped or a topic confirmed. |
| `POST` | `/api/guides/{id}/ai-check` | Check the guide with AI again. If the model gives no answer, it changes nothing and answers 502, 503 or 504. |
| `POST` | `/api/guides/{id}/approval` | Lock the draft and open its patient page. |
| `POST` | `/api/guides/{id}/draft` | Start a new draft from the approved version. |
| `POST` | `/api/guides/line-group` | The group that a line's words put it in, and whom they say it is for, before it is saved. Saves nothing. |
| `GET` | `/api/guides/{id}/copy` | The version that patients see, as the copy that `?code=` stands for, with the lines for some patients and what it answers to the three questions. Without a known code, it has every line. |
| `POST` | `/api/guides/{id}/copy/code` | The code for what staff chose, and on which version. If patients see another version by now, it answers 409. Saves nothing. |
| `GET` | `/api/patient-guides/{slug}` | What a patient link shows: a published guide, or whom to call if it was withdrawn. `?code=` gives the copy for one patient. |
| `GET` | `/api/surgeries` | The list of surgeries, with every name. No screen uses it. |
| `GET` | `/api/surgeries/{id}` | One surgery and every published page on it: title, publisher, date, licence, link, whether it is past its review date, and whether a draft uses it. |
| `POST` | `/api/surgeries/search` | What the app has for a typed name. See [How a surgery is found](#how-a-surgery-is-found). Saves nothing. |

Every change to a draft sends the `revision` of the review it was made on in an `If-Match` header, and gets the new review back. It answers 412 if the guide has changed since, and 409 if the guide is approved, a problem is still open, a topic isn't confirmed or the text may hold patient details.

## Project structure

```
postopcare-ai/
├── src/
│   ├── app/                       Next.js App Router
│   │   ├── page.tsx               Start page
│   │   ├── guides/new/            Source page
│   │   ├── guides/[id]/review/    Review page
│   │   ├── guides/[id]/fit/       Fit an approved guide to one patient
│   │   ├── guides/[id]/hand-over/ Print it, show its QR code or copy its link
│   │   └── h/[slug]/              Patient page and printout
│   ├── components/
│   │   ├── clinic/start/          Start page
│   │   ├── clinic/source/         Source page
│   │   ├── clinic/review/         Review page
│   │   ├── clinic/copy/           Fitting a guide and handing it over
│   │   ├── patient/               Patient page and printout
│   │   └── ui/                    Shared buttons and cards
│   ├── lib/                       Frontend utilities
│   ├── types/                     Shared TS types
│   └── backend/
│       ├── api/main.py            FastAPI composition root
│       ├── api/guides.py          Makes a guide from a sheet, a draft or the sample
│       ├── api/reviews.py         Review page and approval
│       ├── api/patient_guides.py  What a patient link shows
│       ├── api/patient_copies.py  Fits an approved guide to one patient
│       ├── api/surgeries.py       List of surgeries, the search in it, and the pages on each
│       ├── core/                  Model client, patient details, wording rules
│       │   ├── sheets/            Recognizes a pasted sheet and sorts it into lines
│       │   ├── drafting/          Drafts a guide from published pages
│       │   ├── surgeries/         The one list of surgeries, and how a name is found
│       │   ├── review/            Changes, decisions and what is left to settle
│       │   ├── ai_check/          Lets a model compare the lines with what they are based on
│       │   └── checks/            Rules that find gaps in a guide before approval, without AI
│       ├── db/                    SQLAlchemy models and migrations
│       ├── ingestion/             Licensed source packets, sheet and draft importers, PubMed search
│       ├── prompts/               What the model is told for each of its tasks
│       └── tests/                 Backend test suite
├── public/                        Static assets
└── package.json
```

## Design choices worth noting

- **Addresses are hard to guess.** Patient links and review pages use 12 random letters and digits. There is no login, so anyone with the address can open the page. The browser that made a guide lists it on the start page. Any other needs the address.
- **The frontend and backend are separate.** The Next.js app talks to FastAPI over JSON. The API accepts browser calls from port 3000 on the same machine only.

## Roadmap

- Optional translation pass (Spanish first) once the English pipeline is stable
- Procedure-specific evidence freshness checks and re-ingestion jobs
- Optional Postgres deployment recipe for production use

## License

This project is released under the MIT License. See [LICENSE](LICENSE) for details.

The patient advice in [`src/backend/ingestion/source_packets/`](src/backend/ingestion/source_packets/) belongs to its publishers and keeps their terms.
