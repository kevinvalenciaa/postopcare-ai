import { GuideHasChanged } from '@/lib/clinicApi';
import { GuideChange } from '@/lib/guideChanges';
import { FailureNotice } from '../FailureNotice';
import { PatientDetailsWarning } from '../PatientDetailsWarning';
import { useConfirmedSend } from '../useConfirmedSend';
import { FocusAfter, useReview } from './ReviewContext';

interface SaveOptions {
  /** What the form would save as it is filled in now. */
  change: GuideChange;
  focusAfter: FocusAfter;
  onSaved?: () => void;
}

/** Saves one form or button. `problem` says beside it what stopped the change. */
export function useSave({ change, focusAfter, onSaved }: SaveOptions) {
  const { save } = useReview();
  const { outcome, submit, confirm } = useConfirmedSend<GuideChange>(async (sent, confirmed) => {
    await save(sent, confirmed, focusAfter);
    onSaved?.();
  });
  return {
    isSaving: outcome.status === 'sending',
    submit: () => submit(change),
    problem: (
      <>
        {outcome.status === 'details-found' && (
          <PatientDetailsWarning
            details={outcome.details}
            onConfirm={() => confirm(change, outcome.details)}
          />
        )}
        {outcome.status === 'failed' && !isShownByThePage(outcome.error) && (
          <FailureNotice title="We couldn’t save this" onRetry={() => submit(change)}>
            {outcome.error.message} Nothing was changed.
          </FailureNotice>
        )}
      </>
    ),
  };
}

/** This form may be gone from the page once the guide has changed. */
function isShownByThePage(error: Error): boolean {
  return error instanceof GuideHasChanged;
}
