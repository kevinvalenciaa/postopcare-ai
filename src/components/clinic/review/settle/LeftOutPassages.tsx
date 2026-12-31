'use client';

import { addLeftOut, leaveOut } from '@/lib/guideChanges';
import { GuideReview, LeftOutPassage, Passage, Problem } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { ChangeButton } from '../ChangeButton';
import { PassageCard, PassageCredit } from '../Passages';
import { FocusAfter, useDraft } from '../ReviewContext';
import { problemAnchor } from '../anchors';

/** What the pages forbid or give a time, and no line says. Each passage needs its own answer. */
export function LeftOutPassages({ problem }: { problem: Problem }) {
  const { chooseProblem, focusOnNextProblem } = useDraft();

  /** An added line can bring up a riskier problem, and the rest of this question comes first. */
  function focusAfter(review: GuideReview): string {
    if (!isOpen(problem.key, review)) return focusOnNextProblem(review);
    chooseProblem(problem.key);
    return problemAnchor(problem.key);
  }

  return (
    <>
      <p className="text-sm text-gray-700">
        The published pages say this, and no line of the guide does.
      </p>
      <ul className="mt-2 divide-y">
        {problem.leftOut.map((passage) => (
          <LeftOutItem key={passage.key} passage={passage} focusAfter={focusAfter} />
        ))}
      </ul>
    </>
  );
}

function isOpen(key: string, review: GuideReview): boolean {
  return review.status === 'draft' && review.problems.some((problem) => problem.key === key);
}

/** Apart from the capital and the full stop that a part of a sentence gets as a line. */
function hasSameWords(passage: string, line: string): boolean {
  const [one, other] = [passage, line].map((text) => text.toLowerCase().replace(/\.$/, ''));
  return one === other;
}

const idOf = ({ link, text }: Passage) => `${link}${text}`;

interface LeftOutItemProps {
  passage: LeftOutPassage;
  focusAfter: FocusAfter;
}

function LeftOutItem({ passage: { key, text, passages }, focusAfter }: LeftOutItemProps) {
  const textId = `${key}-text`;
  const shared = { focusAfter, 'aria-describedby': textId };

  return (
    <li className="py-4 last:pb-0">
      <p id={textId} className="font-medium whitespace-pre-line wrap-anywhere">
        {text}
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <ChangeButton
          {...shared}
          variant="default"
          className={primaryButtonClass}
          change={addLeftOut(key)}
        >
          Add this line
        </ChangeButton>
        <ChangeButton {...shared} change={leaveOut(key)}>
          Leave it out
        </ChangeButton>
      </div>
      <div className="mt-2 space-y-2">
        {passages.map((passage) =>
          hasSameWords(passage.text, text) ? (
            <PassageCredit key={idOf(passage)} passage={passage} />
          ) : (
            <PassageCard key={idOf(passage)} passage={passage} />
          )
        )}
      </div>
    </li>
  );
}
