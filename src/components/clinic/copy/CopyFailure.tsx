import { OtherVersionOpen } from '@/lib/clinicApi';
import { fitPath } from '@/lib/copyAddress';
import { FailureNotice } from '../FailureNotice';

interface CopyFailureProps {
  id: string;
  failure: Error;
  onRetry: () => void;
}

export function CopyFailure({ id, failure, onRetry }: CopyFailureProps) {
  if (failure instanceof OtherVersionOpen) {
    return (
      <FailureNotice
        title="This guide has changed"
        retryLabel="Open the current version"
        onRetry={() => window.location.assign(fitPath(id))}
      >
        {failure.message} Its lines can differ, so fit it to the patient again.
      </FailureNotice>
    );
  }
  return (
    <FailureNotice title="We can’t make this copy right now" onRetry={onRetry}>
      {failure.message} Your choices are still here.
    </FailureNotice>
  );
}
