'use client';

import { ChevronDown } from 'lucide-react';
import { Problem } from '@/types/clinicGuide';
import { ProblemCard } from './ProblemCard';
import { useDraft } from './ReviewContext';
import { Tag } from './Tag';
import { PROBLEM_KINDS } from './labels';

export function ProblemList() {
  const { review } = useDraft();

  return (
    <section aria-labelledby="problems-heading">
      <h2 id="problems-heading" className="text-lg font-semibold">
        {headingFor(review.problems.length)}
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        The checks compare wording and numbers. They don’t judge medical advice, and they can miss
        things.
      </p>
      <ol className="mt-4 space-y-3">
        {review.problems.map((problem) => (
          <li key={problem.key}>
            <ProblemItem problem={problem} />
          </li>
        ))}
      </ol>
    </section>
  );
}

/** One problem is open at a time. The others are one row each. */
export function ProblemItem({ problem }: { problem: Problem }) {
  const { openProblem } = useDraft();
  return problem === openProblem ? (
    <ProblemCard problem={problem} />
  ) : (
    <ProblemRow problem={problem} />
  );
}

function ProblemRow({ problem }: { problem: Problem }) {
  const { chooseProblem } = useDraft();
  const { label, tone } = PROBLEM_KINDS[problem.kind];

  return (
    <div className="relative flex items-center gap-3 rounded-xl border bg-white px-4 py-3 shadow-sm hover:bg-gray-50">
      <div className="min-w-0 flex-1">
        <Tag tone={tone}>{label}</Tag>
        <h3 className="mt-1 wrap-anywhere">
          <button
            type="button"
            aria-expanded={false}
            className="text-left after:absolute after:inset-0 after:rounded-xl"
            onClick={() => chooseProblem(problem.key)}
          >
            {problem.message}
          </button>
        </h3>
      </div>
      <ChevronDown className="h-5 w-5 shrink-0 text-gray-600" aria-hidden />
    </div>
  );
}

function headingFor(count: number): string {
  if (count === 0) return 'No problems left to settle';
  return count === 1 ? '1 problem to settle' : `${count} problems to settle`;
}
