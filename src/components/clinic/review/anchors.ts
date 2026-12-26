import { DraftReview, GuideReview, Problem, SheetLine } from '@/types/clinicGuide';

// Elements that a link or a finished change moves the focus to.
export const GUIDE_HEADING = 'guide-heading';
export const SHEET_HEADING = 'sheet-heading';
export const CHANGES_HEADING = 'changes-heading';
export const APPROVE_BAR = 'approve';
export const PHONE_FORM = 'phone-form';

export const lineAnchor = (id: number) => `line-${id}`;
export const problemAnchor = (key: string) => `problem-${key}`;
export const suggestionAnchor = (key: string) => key;

export interface NumberedLine extends SheetLine {
  number: number;
}

/** Numbers the lines, so that a problem can name them. */
export function numbered(lines: SheetLine[]): NumberedLine[] {
  return lines.map((line, index) => ({ ...line, number: index + 1 }));
}

export function linesOf(problem: Problem, { lines }: DraftReview): NumberedLine[] {
  return numbered(lines).filter((line) => problem.lineIds.includes(line.id));
}

/** The problem the clinician chose. Once it is settled, the riskiest one left. */
export function openProblemOf(review: GuideReview, chosenKey: string | null): Problem | undefined {
  if (review.status !== 'draft') return undefined;
  return review.problems.find((problem) => problem.key === chosenKey) ?? review.problems[0];
}

/** For a new line, which goes last. */
export function lastLineAnchor(review: GuideReview): string {
  const last = review.status === 'draft' ? review.lines.at(-1) : undefined;
  return last ? lineAnchor(last.id) : SHEET_HEADING;
}
