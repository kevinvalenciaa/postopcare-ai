import { useId } from 'react';
import { AiFinding, Problem } from '@/types/clinicGuide';
import { MarkedText } from '../MarkedText';
import { PassageCard } from '../Passages';
import { useDraft } from '../ReviewContext';
import { linesOf } from '../anchors';
import { KeepButton } from './KeepButton';
import { LineToSettle } from './LineToSettle';

interface AiComparisonProps {
  problem: Problem;
  finding: AiFinding;
}

/** A line beside what it is based on, or beside the line that it contradicts. */
export function AiComparison({ problem, finding }: AiComparisonProps) {
  const lines = linesOf(problem, useDraft().review);

  return (
    <div className="@container space-y-4">
      <div className="grid gap-4 @md:grid-cols-2">
        {lines.map((line) => {
          const marked = finding.lines.find(({ lineId }) => lineId === line.id);
          return (
            <Side key={line.id} heading={`Patients read under “${marked?.heading}”`}>
              <LineToSettle line={line} problemKey={problem.key} words={marked?.words} />
            </Side>
          );
        })}
        {finding.basisWords !== null && <Basis problem={problem} finding={finding} />}
      </div>
      <p className="text-sm text-gray-700">
        The AI only compared the words, and it can be wrong. Change what is wrong, or keep it as it is.
      </p>
      <div className="flex flex-wrap gap-3">
        <KeepButton problem={problem} />
      </div>
    </div>
  );
}

function Basis({ problem, finding: { basisWords, isFromTheSheet } }: AiComparisonProps) {
  const passage = problem.passages.at(0);
  if (!passage) return null;
  if (!isFromTheSheet) {
    return (
      <Side heading="Its source says">
        <PassageCard passage={passage} words={basisWords} />
      </Side>
    );
  }
  return (
    <Side heading="Your sheet says">
      <blockquote className="rounded-lg bg-gray-100 p-3 whitespace-pre-line wrap-anywhere">
        <MarkedText text={passage.text} words={basisWords} />
      </blockquote>
    </Side>
  );
}

/** One half of a comparison, or all of it when a line is only compared with itself. */
function Side({ heading, children }: { heading: string; children: React.ReactNode }) {
  const headingId = useId();
  return (
    <section aria-labelledby={headingId} className="only:col-span-full">
      <h4 id={headingId} className="mb-2 text-sm font-semibold">
        {heading}
      </h4>
      {children}
    </section>
  );
}
