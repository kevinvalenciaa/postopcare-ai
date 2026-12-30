import { Problem } from '@/types/clinicGuide';
import { Passages } from './Passages';
import { isAboutPhones } from './PhonesToRead';
import { ProblemTags } from './ProblemTags';
import { SheetQuote } from './SheetQuote';
import { problemAnchor } from './anchors';
import { SettleProblem } from './settle/SettleProblem';

/** The one problem that is open. Its controls come first, and the sources below them. */
export function ProblemCard({ problem }: { problem: Problem }) {
  const messageId = `${problemAnchor(problem.key)}-message`;

  return (
    <article
      id={problemAnchor(problem.key)}
      tabIndex={-1}
      aria-labelledby={messageId}
      className="scroll-mt-4 rounded-xl border-2 border-blue-700 bg-white p-4 shadow-sm focus:outline-2 focus:outline-offset-2 focus:outline-blue-700 sm:p-5"
    >
      <ProblemTags problem={problem} />
      <h3 id={messageId} className="mt-2 text-lg font-semibold wrap-anywhere">
        {problem.message}
      </h3>
      {problem.sheetRows && <SheetRows rows={problem.sheetRows} />}
      <div className="mt-4">
        <SettleProblem problem={problem} />
      </div>
      {!problem.aiFinding && <Sources problem={problem} />}
    </article>
  );
}

/** Above the controls, for nobody can put back lost words without seeing them. */
function SheetRows({ rows }: { rows: string }) {
  return (
    <>
      <h4 className="mt-4 mb-2 text-sm font-semibold">Your sheet says</h4>
      <SheetQuote text={rows} />
    </>
  );
}

function Sources({ problem }: { problem: Problem }) {
  const { kind, passages, sheetRows, disagreement, leftOut } = problem;
  if (isAboutPhones(problem) || sheetRows || leftOut.length > 0) return null;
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
