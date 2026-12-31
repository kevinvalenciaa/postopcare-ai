import {
  ActionLevel,
  Amount,
  DraftReview,
  FillIn,
  LineToFill,
  NumberBox,
} from '@/types/clinicGuide';
import { amountInWords, EMPTY_AMOUNT, hasAnswer, TypedAmount } from './amounts';

/** The words of the lines that a problem is about, by line id. */
export type LineTexts = Record<number, string>;

/** What a clinician filled in to settle one problem. */
export interface FilledIn {
  /** What the lines said then. */
  lines: LineTexts;
  amounts: Partial<Record<Amount, TypedAmount>>;
  /** The lines as they reworded them, by line id. Null while the boxes decide. */
  wording: LineTexts | null;
  /** What they chose for reworded lines, by line id. Null once newer words rule it out. */
  groups: Record<number, ActionLevel | null>;
  /** The wording that wasn't saved because a line of it needs a group. */
  refused: LineTexts | null;
}

const NOTHING_FILLED_IN: Omit<FilledIn, 'lines'> = {
  amounts: {},
  wording: null,
  groups: {},
  refused: null,
};

const NOT_FILLED_IN = '___';

/** The amounts to ask for, each once, in the order the lines need them. */
export function amountsIn({ lines }: FillIn): Amount[] {
  const boxes = lines.flatMap((line) => line.parts.filter(isBox));
  return [...new Set(boxes.map((box) => box.asksFor))];
}

export function textsOf({ lines }: FillIn, review: DraftReview): LineTexts {
  const ids = lines.map(({ lineId }) => lineId);
  return Object.fromEntries(
    review.lines.filter(({ id }) => ids.includes(id)).map(({ id, text }) => [id, text])
  );
}

/**
 * What was filled in for these lines. It doesn't count for other words or another line, even if the
 * problem has the same key: it would undo a correction, or put a number where nobody typed it.
 */
export function filledInFor(lines: LineTexts, last: FilledIn | undefined): FilledIn {
  return last && isSame(last.lines, lines) ? last : { ...NOTHING_FILLED_IN, lines };
}

function isSame(before: LineTexts, now: LineTexts): boolean {
  const ids = Object.keys({ ...before, ...now }).map(Number);
  return ids.every((id) => before[id] === now[id]);
}

export function isStarted({ amounts, wording }: FilledIn): boolean {
  return wording !== null || Object.values(amounts).some(hasAnswer);
}

export function answerTo(asksFor: Amount, { amounts }: FilledIn): string | null {
  return amountInWords(asksFor, amounts[asksFor] ?? EMPTY_AMOUNT);
}

/** What patients will read. A box without an answer is left blank. */
export function finishedLine({ lineId, parts }: LineToFill, filledIn: FilledIn): string {
  const fromTheBoxes = parts.map((part) =>
    isBox(part) ? (answerTo(part.asksFor, filledIn) ?? NOT_FILLED_IN) : part
  );
  return filledIn.wording?.[lineId] ?? fromTheBoxes.join('');
}

function isBox(part: string | NumberBox): part is NumberBox {
  return typeof part !== 'string';
}
