# How a pasted sheet is handled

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
- **No words disappear.** Any words of the sheet that are in no line are listed under "Left out of the guide", page numbers too. What only the layout said, such as colors or merged cells, isn't read.
- **A lost "not" or number is a problem, not only an entry in that list.** After the sorting, a rule compares the pasted text with the guide and knows nothing about how the sheet was read. Every "not", "never", "avoid", "until" and the like, and every number, has to be in a line. So "Try not to" can't vanish between two pages, and neither can the "6." below "You may drive after week". Two halves of a sentence have to be in the same line, and what stands below "Avoid:" has to say so. The problem shows the rows of the sheet. Page numbers, dates, form numbers and the numbers of a list may go. So may words that a reviewer changed or deleted. The rule only compares words, so it doesn't notice a don't that stayed in one line with something that doesn't belong to it.
- **A heading that says when, in which case or for whom stays with its rows.** "Take a bath" below "Six weeks after surgery", "If you have a drain" or "For your family" is wrong without it. The code puts such a heading in front of each row, or keeps the heading and its rows in one line. A second rule then compares the pasted text with the guide: a row whose line lost its heading becomes a problem that shows both. That rule doesn't need to know the heading. Only one whose every word is known to limit nothing, such as "Bathing" or "Activity", may stay behind, so "Dry socket" and "Grandparents" raise a problem too. "Today" isn't put in front of a row, because patients read the guide on other days: the rule asks unless the row has an end of its own. The rule can miss an unusual heading that only its place on the page gives away, such as a plain row in a list without bullets, or an operation right below the title of the sheet.
- **A line that opens with exactly one condition is only for those patients,** such as "If you have a drain, empty it twice a day." or "Empty it twice a day" below "If you have a drain:". The five conditions are a drain, stitches to take out, a blood thinner, an opioid and acetaminophen. The review page marks the line, and [the guide can then be fitted](handing-over.md) without it. The code decides this from the sheet's words and layout, never the model.
- **A list for some patients ends at the first doubt.** After an empty line, a page break, other bullets or numbers that start again, nobody can tell whether "If you have a drain:" still counts. So that row and every one after it stay for everyone in their own words, and a problem asks the clinician about them. "Do not:" is different: its list goes on after a gap, because "Swim" alone would allow it.
- **A finished rule is no heading.** "If you take a blood thinner, call us" says everything itself, even without a full stop. It becomes a line of its own, and the rows below it stay for everyone.
- **A sign below such a rule is a question.** "If you have a fever, call 911" is finished without the "Pus" below it, so "Pus" becomes a line that doesn't say to call. A rule on the review page asks whether it belongs to the one above. It leaves out what surely is advice, such as "Do not drink alcohol", and asks about anything else, "Small meals" too. Filing the line under the same action, or a more urgent one, settles it.
- **Anything less clear stays for everyone,** because a line that is left out by mistake can hurt someone. That covers "If you have a drain or a catheter", "Unless you have a drain", "If your drain was removed", a line that goes on with something else, such as "empty it daily and walk every day", and "If you have stitches", because some stitches dissolve. The reviewer can still mark such a line.
- **Patient details stop the request.** The API looks at everything that is pasted or typed for emails, dates, record numbers and labels such as "Patient name:". Someone has to remove them, or confirm that those exact details aren't about a patient. A name with no label isn't found.
- **A failure saves nothing.** The model gets two minutes to sort the sheet. After that, or after any other failure, everything typed stays in the form, with the reason and a "Try again" button. Only a failed [AI check](ai-check.md) doesn't count: the guide opens without it.
- **The pasted text is never written to a log.**
