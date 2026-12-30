import Link from 'next/link';
import { ArrowRight, Lock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { startNewDraft } from '@/lib/guideChanges';
import { longDate } from '@/lib/longDate';
import { PublishedReview } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { primaryButtonClass } from '../buttonStyles';
import { ChangeButton } from './ChangeButton';
import { ChangesPanel } from './ChangesPanel';
import { GUIDE_HEADING } from './anchors';

export function PublishedView({ review }: { review: PublishedReview }) {
  const { versionNumber, signedByName, signedOn, patientPath } = review;

  return (
    <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
      <Panel aria-labelledby="approved-heading">
        <h2 id="approved-heading" className="flex items-center gap-2 text-lg font-semibold">
          <Lock className="h-5 w-5 shrink-0" aria-hidden />
          Version {versionNumber} is approved and locked
        </h2>
        <p className="mt-2 text-gray-700">
          Signed by {signedByName} on {longDate(signedOn)}. This is a demo: no clinician reviewed
          it, and the patient page says so.
        </p>
        <Button asChild size="lg" className={`mt-4 h-12 text-base ${primaryButtonClass}`}>
          <Link href={patientPath}>
            Open the patient page
            <ArrowRight aria-hidden />
          </Link>
        </Button>
        <div className="mt-6 border-t pt-4">
          <p className="mb-3 text-gray-700">
            To change anything, start a new version. Patients keep seeing version {versionNumber}{' '}
            until you approve the new one.
          </p>
          <ChangeButton change={startNewDraft()} focusAfter={() => GUIDE_HEADING}>
            Change this guide
          </ChangeButton>
        </div>
      </Panel>
      <ChangesPanel />
    </div>
  );
}
