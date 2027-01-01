import { DraftReview, FillIn, GuideReview } from '@/types/clinicGuide';
import { FilledIn, filledInFor, finishedLine, isStarted, textsOf } from './settle/finishedLine';
import {
  editOf,
  FilledInByProblem,
  hasChanged,
  isUpToDate,
  lineIn,
  TypedLine,
} from './useTypedText';

// What is filled in for a problem only counts while all of its lines say the same. After that its
// boxes are empty, and what they held is offered as an edit of each line.

/** What someone filled in, as text, once a change by somebody else has cleared the boxes for it. */
export function finishedLinesToOffer(
  filledIn: FilledInByProblem,
  before: GuideReview,
  now: GuideReview
): TypedLine[] {
  return clearedBoxes(filledIn, before, now).flatMap(({ finished }) => finished);
}

/**
 * The same after a change of one's own. What they settled or changed themselves is done, but one
 * line of a problem can clear the boxes for the others, too.
 */
export function finishedNeighborsToOffer(
  filledIn: FilledInByProblem,
  before: GuideReview,
  now: GuideReview
): TypedLine[] {
  if (now.status !== 'draft') return [];
  const stillOpen = new Set(now.problems.map(({ key }) => key));
  return clearedBoxes(filledIn, before, now)
    .filter(({ problemKey }) => stillOpen.has(problemKey))
    .flatMap(({ finished }) => finished)
    .filter((form) => hasChanged(form) && isUpToDate(form, now));
}

interface ClearedBoxes {
  problemKey: string;
  /** Its lines, with what was filled in. */
  finished: TypedLine[];
}

function clearedBoxes(
  filledIn: FilledInByProblem,
  before: GuideReview,
  now: GuideReview
): ClearedBoxes[] {
  if (before.status !== 'draft') return [];
  return before.problems.flatMap(({ key, fillIn }) => {
    if (!fillIn) return [];
    const typed = filledInFor(textsOf(fillIn, before), filledIn[key]);
    if (!isStarted(typed) || isInBoxes(typed, key, now)) return [];
    return [{ problemKey: key, finished: finishedLines(fillIn, typed, before) }];
  });
}

/** Whether the boxes still show it: the problem is there, and all of its lines are the same. */
function isInBoxes(typed: FilledIn, problemKey: string, now: GuideReview): boolean {
  if (now.status !== 'draft') return false;
  const fillIn = now.problems.find(({ key }) => key === problemKey)?.fillIn;
  return Boolean(fillIn) && filledInFor(textsOf(fillIn!, now), typed) === typed;
}

function finishedLines(fillIn: FillIn, typed: FilledIn, before: DraftReview): TypedLine[] {
  return fillIn.lines.map((line) => {
    const form = editOf(lineIn(before, line.lineId)!, null);
    const text = finishedLine(line, typed);
    const actionLevel = typed.groups[line.lineId] ?? null;
    return { ...form, typed: { ...form.typed, text, actionLevel } };
  });
}
