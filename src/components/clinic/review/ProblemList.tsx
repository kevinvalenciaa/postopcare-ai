import { NumberedProblem } from './anchors';
import { ProblemCard } from './ProblemCard';

export function ProblemList({ problems }: { problems: NumberedProblem[] }) {
  return (
    <section aria-labelledby="problems-heading">
      <h2 id="problems-heading" className="text-lg font-semibold">
        {countOf(problems.length)}
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        The checks compare wording and numbers. They don’t judge medical advice, and they can miss
        things.
      </p>
      <ol className="mt-4 space-y-4">
        {problems.map((problem) => (
          <li key={problem.key}>
            <ProblemCard problem={problem} />
          </li>
        ))}
      </ol>
    </section>
  );
}

function countOf(count: number): string {
  if (count === 0) return 'The checks found no problems';
  return count === 1 ? '1 problem to settle' : `${count} problems to settle`;
}
