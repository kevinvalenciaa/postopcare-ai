import { Amount, FillIn, LineToFill, NumberBox } from '@/types/clinicGuide';

/** Null for a box that is empty again. */
export type Answers = Partial<Record<Amount, string | null>>;

const NOT_FILLED_IN = '___';

/** The amounts to ask for, each once, in the order the lines need them. */
export function amountsIn({ lines }: FillIn): Amount[] {
  const boxes = lines.flatMap((line) => line.parts.filter(isBox));
  return [...new Set(boxes.map((box) => box.asksFor))];
}

/** What patients will read. A box without an answer is left blank. */
export function finishedLine({ parts }: LineToFill, answers: Answers): string {
  return parts
    .map((part) => (isBox(part) ? answers[part.asksFor] || NOT_FILLED_IN : part))
    .join('');
}

function isBox(part: string | NumberBox): part is NumberBox {
  return typeof part !== 'string';
}
