import { Problem } from '@/types/clinicGuide';
import { Passages } from './Passages';
import { isAboutPhones } from './PhonesToRead';
import { Tag } from './Tag';
import { problemAnchor } from './anchors';
import { PROBLEM_KINDS } from './labels';
import { SettleProblem } from './settle/SettleProblem';

/** The one problem that is open. Its controls come first, and the sources below them. */
export function ProblemCard({ problem }: { problem: Problem }) {
  const { label, tone } = PROBLEM_KINDS[problem.kind];
  const messageId = `${problemAnchor(problem.key)}-message`;

  return (
    <article
      id={problemAnchor(problem.key)}
      tabIndex={-1}
      aria-labelledby={messageId}
      className="scroll-mt-4 rounded-xl border-2 border-blue-700 bg-white p-4 shadow-sm focus:outline-2 focus:outline-offset-2 focus:outline-blue-700 sm:p-5"
    >
      <Tag tone={tone}>{label}</Tag>
      <h3 id={messageId} className="mt-2 text-lg font-semibold wrap-anywhere">
        {problem.message}
      </h3>
      <div className="mt-4">
        <SettleProblem problem={problem} />
      </div>
      <Sources problem={problem} />
    </article>
  );
}

function Sources({ problem }: { problem: Problem }) {
  const { kind, passages, disagreement } = problem;
  if (isAboutPhones(problem)) return null;
  if (passages.length === 0) {
    if (kind === 'mixed_sides') return null; // no source could say which column an item was in
    return <p className="mt-5 text-sm text-gray-700">No published source we have covers this.</p>;
  }
  return (
    <>
      <h4 className="mt-5 text-sm font-semibold">What published sources say</h4>
      {disagreement && (
        <p className="mt-1 text-sm">Published sources disagree on this: {disagreement}</p>
      )}
      <Passages passages={passages} />
    </>
  );
}
