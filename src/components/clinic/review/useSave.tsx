import { useState } from 'react';
import { GuideHasChanged, ItemsInNoLine, mayWorkLater } from '@/lib/clinicApi';
import { GuideChange, withLeftOut } from '@/lib/guideChanges';
import { FailureNotice } from '../FailureNotice';
import { PatientDetailsWarning } from '../PatientDetailsWarning';
import { useConfirmedSend } from '../useConfirmedSend';
import { LeftOutQuestion } from './LeftOutQuestion';
import { SaveOptions, useReview } from './ReviewContext';

interface UseSaveOptions extends Omit<SaveOptions, 'confirmed'> {
  /** What the form would save as it is filled in now. */
  change: GuideChange;
  /** What the notice says when it fails. */
  failureTitle?: string;
}

/** Saves one form or button. `problem` says beside it what stopped the change. */
export function useSave({
  change,
  failureTitle = 'We couldn’t save this',
  ...options
}: UseSaveOptions) {
  const { save } = useReview();
  const { outcome, submit, confirm } = useConfirmedSend<GuideChange>((sent, confirmed) =>
    save(sent, { ...options, confirmed })
  );
  const [leftOut, setLeftOut] = useState<string[]>([]);
  const answered = withLeftOut(change, leftOut);

  function leaveOut(items: string[]) {
    const all = [...leftOut, ...items];
    setLeftOut(all);
    submit(withLeftOut(change, all));
  }

  return {
    isSaving: outcome.status === 'sending',
    submit: () => submit(answered),
    problem: (
      <>
        {outcome.status === 'details-found' && (
          <PatientDetailsWarning
            details={outcome.details}
            onConfirm={() => confirm(answered, outcome.details)}
          />
        )}
        {outcome.status === 'failed' && outcome.error instanceof ItemsInNoLine && (
          <LeftOutQuestion items={outcome.error.items} onLeaveOut={leaveOut} />
        )}
        {outcome.status === 'failed' && !hasItsOwnNotice(outcome.error) && (
          <FailureNotice
            title={failureTitle}
            onRetry={mayWorkLater(outcome.error) ? () => submit(answered) : undefined}
          >
            {outcome.error.message} Nothing was changed.
          </FailureNotice>
        )}
      </>
    ),
  };
}

/** The page says that the guide has changed, for this form may be gone from it by then. */
function hasItsOwnNotice(error: Error): boolean {
  return error instanceof GuideHasChanged || error instanceof ItemsInNoLine;
}
