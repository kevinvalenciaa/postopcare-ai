import { Problem } from '@/types/clinicGuide';
import { PhoneForm } from '../PhoneForm';
import { PhonesToRead } from '../PhonesToRead';
import { useDraft } from '../ReviewContext';
import { linesOf } from '../anchors';
import { AiComparison } from './AiComparison';
import { FillInForm } from './FillInForm';
import { KeepButton } from './KeepButton';
import { LeftOutPassages } from './LeftOutPassages';
import { LineToSettle } from './LineToSettle';
import { MissingLine } from './MissingLine';
import { ReadingButtons } from './ReadingButtons';

/** Every way to settle one problem, the most direct one first. */
export function SettleProblem({ problem }: { problem: Problem }) {
  const { focusOnNextProblem } = useDraft();
  if (problem.missing === 'phone_numbers') return <PhoneForm focusAfter={focusOnNextProblem} />;
  if (problem.leftOut.length > 0) return <LeftOutPassages problem={problem} />;
  if (problem.missing) return <MissingLine problem={problem} topic={problem.missing} />;
  if (problem.aiFinding) return <AiComparison problem={problem} finding={problem.aiFinding} />;
  return <LinesToSettle problem={problem} />;
}

function LinesToSettle({ problem }: { problem: Problem }) {
  const { review } = useDraft();
  const lines = linesOf(problem, review);
  const hasReadings = problem.readings.length > 0;
  const isSelfExplanatory =
    problem.fillIn !== null || hasReadings || problem.kind === 'no_source';

  return (
    <div className="space-y-4">
      {problem.fillIn && <FillInForm fillIn={problem.fillIn} problemKey={problem.key} />}
      {!isSelfExplanatory && (
        <p className="text-sm text-gray-700">
          What it needs: {problem.needs.map((need) => need.text).join(', and ')}.
        </p>
      )}
      {hasReadings && <ReadingButtons line={lines[0]} readings={problem.readings} />}
      {lines.map((line) => (
        <LineToSettle key={line.id} line={line} problemKey={problem.key} />
      ))}
      {problem.kind === 'other_number' && <ClinicNumbers />}
      <div className="flex flex-wrap gap-3 empty:hidden">
        <KeepButton problem={problem} />
      </div>
    </div>
  );
}

/** The two numbers to compare a line's number with. They can be the wrong ones. */
function ClinicNumbers() {
  const { typedText, focusOnNextProblem } = useDraft();
  if (!typedText.phones) return <PhonesToRead />;
  return <PhoneForm focusAfter={focusOnNextProblem} onCancel={typedText.closePhones} />;
}
