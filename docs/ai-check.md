# How AI checks a guide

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

## How well it does

It misses mistakes, and it now and then reports a line that is fine. The page "How we tested" at `/how-we-tested` says how many, and shows each one word for word. We chose the model and the number of answers for few false alarms: another model found more, but gave up to nine false alarms in one guide. That teaches people to click findings away. [How we measure it](../src/backend/tests/evals/README.md) has every number and the commands to repeat them.
