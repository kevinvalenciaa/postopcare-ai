import { ActionLevel, Amount, FillIn, LineToFill, NumberBox } from '@/types/clinicGuide';
import { amountInWords, EMPTY_AMOUNT, hasAnswer, TypedAmount } from './amounts';

/** What a clinician filled in to settle one problem. */
export interface FilledIn {
  amounts: Partial<Record<Amount, TypedAmount>>;
  /** The lines as they reworded them, by line id. Null while the boxes decide. */
  wording: Record<number, string> | null;
  /** What they chose for reworded lines, by line id. Null once newer words rule it out. */
  groups: Record<number, ActionLevel | null>;
  /** The wording that wasn't saved because a line of it needs a group. */
  refused: Record<number, string> | null;
}

export const NOTHING_FILLED_IN: FilledIn = {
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
