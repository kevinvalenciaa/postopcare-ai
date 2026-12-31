# How a surgery is found

The list is one file, [`src/backend/core/surgeries/surgeries.json`](../src/backend/core/surgeries/surgeries.json). The start page, the published sources, the PubMed search and the API all read it. `POST /api/surgeries/search` has six answers for a typed name, and the start page gives each its next step:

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
