# What works today

- **Start page** at `/`: type what surgery the patient had, and get the next step. See [How a surgery is found](surgery-search.md). You can also go straight to your own sheet, or try the sample sheet.
- **Source page** at `/guides/new`: confirm the surgery, choose between your own sheet and published pages, and give both phone numbers. It lists every published page before anything is written, with its publisher, date, licence and link, and says if one is past its review date. Paste a standard sheet, not one filled in for a patient.
- **Fit to the patient** at `/guides/{id}/fit`: tap what an approved guide should say for one patient, and see which lines that changes. See [How a guide is fitted and handed over](handing-over.md).
- **Hand over** at `/guides/{id}/hand-over`: print the copy, let the patient scan its QR code or copy its link, and ask three questions that show whether the patient understood.
- **Guided example:** "Try the sample sheet" opens a sheet with four problems. A slim bar says on each page what to look at and what comes next, up to the patient page. Closing it changes nothing else.
- **How we tested** at `/how-we-tested`: what was tested and how, the results, what was missed, word for word, and what nobody has tested yet.
- **Guides made on this computer:** the start page lists the last ten, with their day and "Draft" or "Approved". The page asks the API each time it opens, and says so if a guide no longer exists or has ended. The list is kept in the browser only, and a guide can be taken off it. There is no sign-in, so the API never lists guides.
- **Review page** at `/guides/{id}/review`: settle the problems, change any line, say which patients a line is for, add suggested lines and approve the guide.
- **One list of surgeries:** 65 operations that are common in the US, each with the plain name that US hospitals use, medical names and short forms. The app finds a surgery by any of them. See [How a surgery is found](surgery-search.md).
- **Published sources for three surgeries:** inguinal hernia repair, laparoscopic gallbladder removal and knee replacement. Any name that finds one of them finds its sources too, such as "TKR", "lap chole" or "Right total knee replacement (TKR)". The source page and the review page say which sources the sheet is compared with. A sheet for another surgery is still checked for what is missing, vague or contradictory, but there is no source to compare it with, and no suggested line.
- **Three finished example guides,** one for each of those surgeries, at addresses that never change. The app adds them when it starts, and [brings them up to date](running.md#after-an-update). They were drafted by the AI model and settled on the review page, with sample values in place of a surgeon's limits. No clinician has reviewed them. Nobody can change them: **Change this guide** starts a copy with an address of its own. See [`src/backend/demo/examples`](../src/backend/demo/examples/README.md).
- **A draft from those sources,** for a clinic without a sheet. See [How a guide is drafted from its sources](drafting.md).
- **Patient page** at `/h/{slug}`: advice for the day, what still has to wait, whom to call, the full guide, and a printout with a QR code. It opens approved guides only.

In a [public demo](running.md#run-it-in-public), pasting and drafting have a daily limit, and visitors' guides end after a day. The pages say so.

Every guide approved here is a demo. It is signed "Demo reviewer", and the patient page says that no clinician reviewed it.
