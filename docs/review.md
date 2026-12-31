# How a guide is reviewed and approved

1. **Settle the problems,** from the rules and from [the AI check](ai-check.md). One is open at a time, the riskiest first, with what published sources say below it. A vague limit has empty number boxes: the app puts the number into the line's own words and shows the finished line before saving. It never proposes a number. The checks are wrong now and then, so most problems can also be kept as they are. A missing phone number, a blank, a table, a line that mixes what to do with what not to do or doesn't show which it is, and a line that its source's terms don't allow need a change.
   - **A list whose heading leaves it open,** such as "At home:" above "Driving", has two buttons. **These are OK** puts "At home: These are OK:" above the items, and **These are don'ts** puts "At home: Avoid these:" there, so patients find them under "Do" or "Avoid", or under "Medicines" if that is the topic of the line. A button is only there if it can't turn anything around: "Common mistakes" can't be OK, and "Stairs with help" has to be written out.
   - **A table is written out,** with the old one in view. Each row typed becomes a line of its own. Rows copied from the table don't, because "Driving" with a ✓ under "No" would then read like something to do. They stay one line, and the page asks about it again. So does any text with a row that doesn't say itself whether it is OK, if the rules ask about that text. An empty cell at the start or the end of a copied row shows as "(empty)". If the new lines leave out something that the table or the list named, or its time, as in "Driving: Not for 2 weeks", the page lists it and asks first. The API refuses the change until then. It compares words, so it also asks about an item that a line has in other words. A line for only some patients doesn't count for what everyone read before.
2. **Change the sheet.** Any line can be edited, deleted or added. A line with new words becomes the clinician's own and no longer credits its old source. The days a line shows on come from its words, such as "for 2 weeks". So does the least urgent group it can go in: a line that says to call 911 is always under "Call 911". The app never moves a line to a less urgent group by itself. If it can't tell from the new words of a line under "Call 911" or "Call us" whether patients should get help, the form asks for its group before it can be saved. **Who it is for** says whether a line is for everyone or only for some patients, such as those with a drain. Until the clinician chooses, a line's own first words decide, as [in a pasted sheet](pasted-sheet.md). A choice that differs from the words stays when they change later. A line for some patients covers nothing for the others: if it is the only one on driving, a line on driving is still missing.
3. **Answer the suggested lines.** These come from published sources, for what the sheet doesn't cover. Each needs its own yes. One that nobody answers stays out, and doesn't block approval.
4. **Approve.** The button stays locked while a problem is open. The API runs the checks again and refuses if one is, or if the guide has changed since the page loaded, such as in another tab. The page also stops if a form still has text that isn't saved, and it asks before anyone leaves or reloads it with such text.

A guide drafted from its sources needs one step more. A pasted sheet is the clinic's own text, but nobody has read a draft before. So its page goes topic by topic, and nobody has to go through a topic twice:

- **What is open on the topic comes first,** such as a limit to fill in, [a warning sign that no line says](#a-warning-sign-that-no-line-says), or [what the draft leaves out](#what-a-draft-leaves-out).
- **Every line has its passage and credit right below it.** A reworded line also shows the credit that patients see for it. A line from the app's own list says that it has no source.
- **One confirmation ends the topic,** such as "These 4 lines say what their sources say". A line that the clinician writes or changes is their own and needs none. A line that comes back or moves to another topic needs a new one. The page and the API both refuse to approve the guide until every topic is confirmed.

The top of the page says how many pages the draft comes from, whether anyone has checked it, and how many lines were dropped and why. What no line uses is listed by page, closed at first. The patient page and the printout say that AI helped to write the guide from the sources listed.

## A warning sign that no line says

A drafted line can quote a passage and say only half of it. "Call us right away if your pain is severe" leaves out "or doesn’t get better when you take pain medicines". So the rules take each passage that sends patients for help apart into its signs, and look for a line that says each of them.

- **If the line that quotes the passage leaves one out,** the problem is on that line and names the missing words: "This line leaves out part of its passage: “doesn’t get better when you take pain medicines”."
- **If no line quotes the passage,** the signs of one list are one problem: "A warning sign from “Inguinal hernia repair” is in no line: “upper back”."
- **Any line for everyone can say a sign,** if it is as urgent as the page. It may be broader than the passage, never narrower: "pain in your leg" covers cramping pain there, and "severe pain" doesn't cover pain that lasts.
- **The app's own warning lines count too.** If a reviewer deletes "Call us right away if your pain gets worse instead of better" and no other line says so, the guide asks about it.
- **Drug labels aren't compared,** because their warnings are only for patients who take that drug. So nobody is asked if a line such as "If you take ibuprofen, stop and call us if you vomit blood" is deleted.

The rules compare words, in [`core/checks/left_out_signs.py`](../src/backend/core/checks/left_out_signs.py) and [`core/checks/said_signs.py`](../src/backend/core/checks/said_signs.py). If they aren't sure that a line says a sign, they ask. So some questions are about a sign that the guide has in other words, and the reviewer can mark those as not needed.

## What a draft leaves out

A model fails by leaving things out, and nobody misses what they never see. So every "do not" and every time on the pages that no line has is a question to answer before the guide can be approved: "Should the guide say this about food and drink too?"

- **There is one question for each topic,** with every passage on it. **Add this line** puts the passage in the guide, in its own words and with its credit, and **Leave it out** records that it was left out on purpose. Both can be undone. No model is asked.
- **Two pages that say the same are one passage,** with both sources below it. "No alcohol for 48 hours" and "no alcohol while you take pain medicine" are two, for one doesn't cover the other.
- **What has a line with a blank isn't asked again.** Lifting, driving, showers, baths, work, sports and the follow-up visit show below the blank what the sources say. A line on driving still doesn't cover driving on pain pills or to the emergency room, and one on sports doesn't cover running, or sports that are off limits for good.
- **Those seven limits can't go missing unnoticed.** If a reviewer deletes one, the guide says so: "No line says when patients may drive." A line on one case doesn't stand in for it, such as "Do not drive to the emergency room", "Never drive on pain pills" or "Don't run". Neither does one that only names the subject, such as "When you shower, make sure the water is not too hot", "Take short showers" or "Bring your medicine list to your visit". "Take only sponge baths for 5 days" counts for showers and baths. Sports can take two lines: one on high-impact sports, and one on when low-impact ones are all right.
- **What isn't for this patient at home isn't asked:** advice for another surgery, for the days before the surgery or for the hospital stay, and sentences that only describe, such as "pain for a few days". The [source packets](../src/backend/ingestion/source_packets/README.md) list each of these with its reason. Anything that isn't on that list is asked.
- **A line can bring up a problem of its own.** "In about a week" doesn't say from which day, and "several weeks" isn't a number. An added passage meets the same checks as any other line.

The rule compares words, in [`core/checks/left_out_limits.py`](../src/backend/core/checks/left_out_limits.py). It can't tell whether advice is right. If it isn't sure that a line says the same, it asks. It reads one sentence at a time, so in "You can fly. Do not lift for 48 hours." the time says nothing about flying. A line for some patients only doesn't count for the others.

## Changes, and the approved version

Every change is listed with the old wording or whom the line was for, and can be undone until the guide is approved.

An approved version is locked for good: the database refuses any change to it. **Change this guide** starts a new draft from it. Patients keep seeing the old version until the new one is approved. The clinician can then also close the older links. A closed link tells patients to call the clinic, at the numbers of the newest approved version.
