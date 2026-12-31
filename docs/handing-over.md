# How a guide is fitted and handed over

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
- **A code that the app doesn't know shows every line.** This covers a damaged link, a code of another version, and one from before the list of choices changed. On the staff's screens, a notice says so too. An [example guide](screens.md) keeps its address when the app updates it, so there the code of an older version still opens that version for the patient. A link without a code works as it always did.
- **Three questions to ask the patient:** "What would make you call us?", "What would make you call 911?" and "What can't you do this week?" Below each one, staff can open what this copy says. For the last one, these are the lines with a "don't" and what still has to wait.
- **The app never sends anything to a patient.** Staff hand over the paper, show the QR code or pass on the link.
