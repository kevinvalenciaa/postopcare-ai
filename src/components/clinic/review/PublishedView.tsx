import { ArrowRight, Lock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { fitPath } from '@/lib/copyAddress';
import { copyExample } from '@/lib/clinicApi';
import { startNewDraft } from '@/lib/guideChanges';
import { longDate } from '@/lib/longDate';
import { PublishedReview } from '@/types/clinicGuide';
import { FullLoadLink } from '../FullLoadLink';
import { Panel } from '../Panel';
import { primaryButtonClass } from '../buttonStyles';
import { NewGuideButton } from '../start/NewGuideButton';
import { ChangeButton } from './ChangeButton';
import { ChangesPanel } from './ChangesPanel';
import { GUIDE_HEADING } from './anchors';

const CHANGE_THIS_GUIDE = 'Change this guide';

export function PublishedView({ id, review }: { id: string; review: PublishedReview }) {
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
        <div className="mt-4 flex flex-wrap gap-3">
          <Button asChild size="lg" className={`h-12 text-base ${primaryButtonClass}`}>
            <FullLoadLink href={fitPath(id)}>
              Fit to a patient
              <ArrowRight aria-hidden />
            </FullLoadLink>
          </Button>
          <Button asChild variant="outline" size="lg" className="h-12 text-base">
            <FullLoadLink href={patientPath}>Open the patient page</FullLoadLink>
          </Button>
        </div>
        <div className="mt-6 border-t pt-4">
          {review.isExample ? <ChangeACopy id={id} /> : <StartNewVersion replaces={versionNumber} />}
        </div>
      </Panel>
      <ChangesPanel />
    </div>
  );
}

function StartNewVersion({ replaces }: { replaces: number }) {
  return (
    <>
      <p className="mb-3 text-gray-700">
        To change anything, start a new version. Patients keep seeing version {replaces} until you
        approve the new one.
      </p>
      <ChangeButton change={startNewDraft()} focusAfter={() => GUIDE_HEADING}>
        {CHANGE_THIS_GUIDE}
      </ChangeButton>
    </>
  );
}

/** Every visitor sees the same example, so what one of them changes is a guide of its own. */
function ChangeACopy({ id }: { id: string }) {
  return (
    <>
      <p className="mb-3 text-gray-700">
        Everyone sees this example, so it stays as it is. You change a copy, which gets an address
        of its own.
      </p>
      <NewGuideButton create={() => copyExample(id)} failureTitle="We couldn’t start a copy">
        {CHANGE_THIS_GUIDE}
      </NewGuideButton>
    </>
  );
}
