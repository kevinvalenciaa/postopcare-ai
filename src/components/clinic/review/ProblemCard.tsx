import { NumberedProblem } from './anchors';
import { PROBLEM_KINDS } from './labels';
import { Passages } from './Passages';
import { Tag } from './Tag';

export function ProblemCard({ problem }: { problem: NumberedProblem }) {
  const { label, tone } = PROBLEM_KINDS[problem.kind];

  return (
    <article
      id={problem.anchor}
      tabIndex={-1}
      aria-labelledby={`${problem.anchor}-message`}
      className="scroll-mt-4 rounded-xl border bg-white p-5 shadow-sm target:border-blue-700"
    >
      <p className="flex items-center gap-2 text-sm text-gray-700">
        Problem {problem.number}
        <Tag tone={tone}>{label}</Tag>
      </p>
      <h3 id={`${problem.anchor}-message`} className="mt-2 font-semibold wrap-anywhere">
        {problem.message}
      </h3>
      {problem.lines.length > 0 && (
        <ul className="mt-3 space-y-1">
          {problem.lines.map((line) => (
            <li key={line.id} className="wrap-anywhere">
              <a href={`#${line.anchor}`} className="text-blue-800 underline">
                Line {line.number}
              </a>
              : <span className="whitespace-pre-line">{line.text}</span>
            </li>
          ))}
        </ul>
      )}
      <h4 className="mt-4 text-sm font-semibold">You need to give</h4>
      <ul className="mt-1 list-disc space-y-1 pl-5">
        {problem.needs.map((need) => (
          <li key={need.id}>{need.text}</li>
        ))}
      </ul>
      <Passages passages={problem.passages} />
    </article>
  );
}
