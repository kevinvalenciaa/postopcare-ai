# How a guide is reviewed and approved

1. **Settle the problems,** from the rules and from [the AI check](ai-check.md). One is open at a time, the riskiest first, with what published sources say below it. A vague limit has empty number boxes: the app puts the number into the line's own words and shows the finished line before saving. It never proposes a number. The checks are wrong now and then, so most problems can also be kept as they are. A missing phone number, a blank, a table, a line that mixes what to do with what not to do or doesn't show which it is, and a line that its source's terms don't allow need a change.
2. **Change the sheet.** Any line can be edited, deleted or added. A line with new words becomes the clinician's own and no longer credits its old source. The days a line shows on come from its words, such as "for 2 weeks". So does the least urgent group it can go in: a line that says to call 911 is always under "Call 911". The app never moves a line to a less urgent group by itself. If the new words of a line under "Call 911" or "Call us" send nobody for help, the form asks for its group before it can be saved. **Who it is for** says whether a line is for everyone or only for some patients, such as those with a drain. Until the clinician chooses, a line's own first words decide, as [in a pasted sheet](pasted-sheet.md). A choice that differs from the words stays when they change later. A line for some patients covers nothing for the others: if it is the only one on driving, a line on driving is still missing.
3. **Answer the suggested lines.** These come from published sources, for what the sheet doesn't cover. Each needs its own yes. One that nobody answers stays out, and doesn't block approval.
4. **Approve.** The button stays locked while a problem is open. The API runs the checks again and refuses if one is, or if the guide has changed since the page loaded, such as in another tab. The page also stops if a form still has text that isn't saved.

A guide drafted from its sources needs one step more. A pasted sheet is the clinic's own text, but nobody has read a draft before. So its page goes topic by topic, and nobody has to go through a topic twice:

- **What is open on the topic comes first,** such as a limit to fill in or a warning sign that no line has.
- **Every line has its passage and credit right below it.** A reworded line also shows the credit that patients see for it. A line from the app's own list says that it has no source.
- **One confirmation ends the topic,** such as "These 4 lines say what their sources say". A line that the clinician writes or changes is their own and needs none. A line that comes back or moves to another topic needs a new one. The page and the API both refuse to approve the guide until every topic is confirmed.

The top of the page says how many pages the draft comes from, whether anyone has checked it, and how many lines were dropped and why. What no line uses is listed by page, closed at first. The patient page and the printout say that AI helped to write the guide from the sources listed.

Every change is listed with the old wording or whom the line was for, and can be undone until the guide is approved.

An approved version is locked for good: the database refuses any change to it. **Change this guide** starts a new draft from it. Patients keep seeing the old version until the new one is approved. The clinician can then also close the older links. A closed link tells patients to call the clinic, at the numbers of the newest approved version.
