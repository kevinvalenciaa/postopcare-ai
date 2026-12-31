import { DraftReview, GuideReview, Problem, SheetLine, Topic } from '@/types/clinicGuide';
import { TOPICS } from './labels';

// Elements that a link or a finished change moves the focus to.
export const GUIDE_HEADING = 'guide-heading';
export const SHEET_HEADING = 'sheet-heading';
export const CHANGES_HEADING = 'changes-heading';
export const APPROVE_BAR = 'approve';
export const AI_CHECK = 'ai-check';
export const PHONE_FORM = 'phone-form';
export const FILL_IN_FORM = 'fill-in-form';

export const lineAnchor = (id: number) => `line-${id}`;
export const problemAnchor = (key: string) => `problem-${key}`;
export const topicAnchor = (topic: Topic) => `topic-${topic}`;
export const suggestionAnchor = (key: string) => key;

export interface NumberedLine extends SheetLine {
  number: number;
}

/** Numbers the lines as the page lists them, so that a problem can name them. */
export function numbered({ lines, drafting }: DraftReview): NumberedLine[] {
  const listed = drafting ? TOPICS.flatMap((topic) => linesOn(topic, lines)) : lines;
  return listed.map((line, index) => ({ ...line, number: index + 1 }));
}

export function linesOn<Line extends SheetLine>(topic: Topic, lines: Line[]): Line[] {
  return lines.filter((line) => line.topic === topic);
}

export function linesOf(problem: Problem, review: DraftReview): NumberedLine[] {
  return numbered(review).filter((line) => problem.lineIds.includes(line.id));
}

/** The problem the clinician chose. Once it is settled, the first one left on the page. */
export function openProblemOf(review: GuideReview, chosenKey: string | null): Problem | undefined {
  if (review.status !== 'draft') return undefined;
  return review.problems.find((problem) => problem.key === chosenKey) ?? problemsListed(review)[0];
}

/** The riskiest first. A drafted guide goes topic by topic, after what is about no topic. */
function problemsListed({ problems, steps }: DraftReview): Problem[] {
  const keys = steps.flatMap((step) => step.problemKeys);
  return [...problems].sort((a, b) => keys.indexOf(a.key) - keys.indexOf(b.key));
}

/** For a new line, which goes last. */
export function lastLineAnchor(review: GuideReview): string {
  const last = review.status === 'draft' ? review.lines.at(-1) : undefined;
  return last ? lineAnchor(last.id) : SHEET_HEADING;
}
