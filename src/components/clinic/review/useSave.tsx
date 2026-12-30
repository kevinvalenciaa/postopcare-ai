import { GuideHasChanged } from '@/lib/clinicApi';
import { GuideChange } from '@/lib/guideChanges';
import { FailureNotice } from '../FailureNotice';
import { PatientDetailsWarning } from '../PatientDetailsWarning';
import { useConfirmedSend } from '../useConfirmedSend';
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
          <FailureNotice title={failureTitle} onRetry={() => submit(change)}>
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
