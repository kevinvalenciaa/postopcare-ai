import { Problem } from '@/types/clinicGuide';
import { PhoneForm } from '../PhoneForm';
import { useDraft } from '../ReviewContext';
import { linesOf } from '../anchors';
import { FillInForm } from './FillInForm';
import { KeepButton } from './KeepButton';
import { LineToSettle } from './LineToSettle';
import { MissingLine } from './MissingLine';

/** Every way to settle one problem, the most direct one first. */
export function SettleProblem({ problem }: { problem: Problem }) {
  const { focusOnNextProblem } = useDraft();
  if (problem.missing === 'phone_numbers') return <PhoneForm focusAfter={focusOnNextProblem} />;
  if (problem.missing) return <MissingLine problem={problem} topic={problem.missing} />;
  return <LinesToSettle problem={problem} />;
}

function LinesToSettle({ problem }: { problem: Problem }) {
  const { review, focusOnNextProblem } = useDraft();
  const isSelfExplanatory = problem.fillIn !== null || problem.kind === 'no_source';

  return (
    <div className="space-y-4">
      {problem.fillIn && <FillInForm fillIn={problem.fillIn} problemKey={problem.key} />}
      {!isSelfExplanatory && (
        <p className="text-sm text-gray-700">
          What it needs: {problem.needs.map((need) => need.text).join(', and ')}.
        </p>
      )}
      {linesOf(problem, review).map((line) => (
        <LineToSettle key={line.id} line={line} problemKey={problem.key} />
      ))}
      {problem.kind === 'other_number' && (
        <div>
          <p className="mb-3 text-sm text-gray-700">Or change the clinic’s two numbers:</p>
          <PhoneForm focusAfter={focusOnNextProblem} />
        </div>
      )}
      <div className="flex flex-wrap gap-3 empty:hidden">
        <KeepButton problem={problem} />
      </div>
    </div>
  );
}
