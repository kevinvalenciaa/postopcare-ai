# API reference

All endpoints are JSON unless noted. Any of them can answer 503 with a `Retry-After` header when too many requests come at the same moment, and 413 when a request has more than a million bytes.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Shows that the API is running. |
| `GET` | `/api/guides/options` | Whether a model can be asked, so that drafting and pasting are on, and the longest sheet. At the daily limit of the public demo, `limit` has the reason and the example guides. |
| `POST` | `/api/guides/sample` | Save the sample sheet as a draft guide. Uses no model. |
| `POST` | `/api/guides` | Sort a pasted sheet into a draft guide, and check it with AI. Answers 409 with a list if the text may hold patient details, 409 with `isNoRecoverySheet` if it is surely no recovery sheet, and 422 with `isTextNotRead` if it has too many rows or goes on too long without a break. |
| `POST` | `/api/guides/drafts` | Draft a guide from the published pages on a surgery, given its id and the clinic's phone numbers, and check it with AI. Answers 404 if the surgery isn't on the list, 409 if it has no sources or a phone number may be a patient detail, and 503 without a key, before any model is asked. |
| `GET` | `/api/guides/{id}/review` | A draft with its open problems, suggested lines and changes, or the approved version. |
| `GET` | `/api/guides/{id}/status` | Only whether a guide is a draft or approved. |
| `PUT` | `/api/guides/{id}/phones` | Set both phone numbers. |
| `POST` | `/api/guides/{id}/lines` | Add a line. Without an `audience`, its first words decide whom it is for. Like every endpoint that takes the words of a line, it answers 422 with `isTextNotRead` if they have too many rows or go on too long without a break. |
| `PUT` | `/api/guides/{id}/lines` | Change the words, topic, group or audience of one or more lines. Without a group, answers 409 with `isGroupMissing` if an urgent line's new words don't clearly send patients for help. |
| `DELETE` | `/api/guides/{id}/lines/{line}` | Delete a line. This, changing a line and writing one out take `was`: the text, topic, group and option that the page showed for it. |
| `POST` | `/api/guides/{id}/lines/{line}/write-out` | Put several lines in the place of a table. This, changing a line and deleting one answer 409 with `itemsInNoLine` if a part of an unclear table or list would be in no line. `leftOut` names the items to leave out. |
| `POST` | `/api/guides/{id}/problems/keep` | Settle a problem without a change. |
| `POST` | `/api/guides/{id}/suggestions/add` | Add a suggested line. |
| `POST` | `/api/guides/{id}/suggestions/skip` | Skip a suggested line. |
| `POST` | `/api/guides/{id}/left-out/add` | Add a passage that no line of a draft covers. |
| `POST` | `/api/guides/{id}/left-out/confirm` | Leave such a passage out on purpose. |
| `POST` | `/api/guides/{id}/topics/confirm` | Confirm that the drafted lines on a topic say what their sources say. |
| `DELETE` | `/api/guides/{id}/edits/{edit}` | Undo a change to a line, given its `before` and `after` in the review. |
| `DELETE` | `/api/guides/{id}/decisions/{decision}` | Undo a problem kept, a line skipped, a passage left out or a topic confirmed. |
| `POST` | `/api/guides/{id}/ai-check` | Check the guide with AI again. If the model gives no answer, it changes nothing and answers 502, 503 or 504. |
| `POST` | `/api/guides/{id}/approval` | Lock the draft and open its patient page. |
| `POST` | `/api/guides/{id}/draft` | Start a new draft from the approved version. |
| `POST` | `/api/guides/line-group` | The group that a line's words put it in, or that the clinician has to choose one, and whom they say it is for, before it is saved. Saves nothing. |
| `GET` | `/api/guides/{id}/copy` | The version that patients see, as the copy that `?code=` stands for, with the lines for some patients and what it answers to the three questions. Without a known code, it has every line. |
| `POST` | `/api/guides/{id}/copy/code` | The code for what staff chose, and on which version. If patients see another version by now, it answers 409. Saves nothing. |
| `GET` | `/api/patient-guides/{slug}` | What a patient link shows: a published guide, or whom to call if it was withdrawn. `?code=` gives the copy for one patient. |
| `GET` | `/api/surgeries` | The list of surgeries, with every name. No screen uses it. |
| `GET` | `/api/surgeries/{id}` | One surgery and every published page on it: title, publisher, date, licence, link, whether it is past its review date, and whether a draft uses it. |
| `POST` | `/api/surgeries/search` | What the app has for a typed name. See [How a surgery is found](surgery-search.md). Saves nothing. |

In the [public demo](running.md#run-it-in-public), the three endpoints that ask a model answer 429 once the daily limit is reached: `POST /api/guides`, `POST /api/guides/drafts` and `POST /api/guides/{id}/ai-check`. A day after a visitor's guide was started, everything under `/api/guides/{id}` and its patient links answer 410 with `hasEnded`.

Every change to a draft sends the `revision` of the review it was made on in an `If-Match` header, and gets the new review back. It answers 412 if the guide has changed since, or if the line isn't what `was` says any more, and 409 if the guide is approved, a problem is still open, a topic isn't confirmed or the text may hold patient details.
