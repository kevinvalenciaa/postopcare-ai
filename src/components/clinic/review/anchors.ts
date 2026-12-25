import { GuideReview, Problem, SheetLine } from '@/types/clinicGuide';

export interface NumberedLine extends SheetLine {
  number: number;
  anchor: string;
}

export interface NumberedProblem extends Omit<Problem, 'lineIds'> {
  number: number;
  anchor: string;
  lines: NumberedLine[];
}

/** Numbers the problems and the lines, so that each can name and link to the other. */
export function numbered({ lines, problems }: Pick<GuideReview, 'lines' | 'problems'>) {
  const numberedLines = lines.map((line, index) => ({
    ...line,
    number: index + 1,
    anchor: `line-${index + 1}`,
  }));
  const numberedProblems = problems.map(({ lineIds, ...problem }, index) => ({
    ...problem,
    number: index + 1,
    anchor: `problem-${index + 1}`,
    lines: numberedLines.filter((line) => lineIds.includes(line.id)),
  }));
  return { lines: numberedLines, problems: numberedProblems };
}
