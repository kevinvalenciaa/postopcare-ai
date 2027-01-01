import Image from 'next/image';
import Link from 'next/link';
import { Smartphone } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { howToOpen } from '@/lib/howToOpen';
import { GuideCopy } from '@/types/guideCopy';
import { Panel } from '../Panel';
import { ClinicGuidedBar } from '../guided/ClinicGuidedBar';
import { CopyHeading } from './CopyHeading';
import { CopyLinkButton } from './CopyLinkButton';
import { PrintCopyButton } from './PrintCopyButton';
import { ThisCopy } from './ThisCopy';
import { ThreeQuestions } from './ThreeQuestions';
import { UnknownCodeNotice } from './UnknownCodeNotice';
import { WorksUntil } from './WorksUntil';

const QR_CODE_PX = 208;

/** Paper first, then the phone. All three ways lead to the same copy. */
export function HandOverScreen({ id, copy }: { id: string; copy: GuideCopy }) {
  const { guide, patientPath, isCodeUnknown, teachBack, endsAt } = copy;
  return (
    <>
      <ClinicGuidedBar guideId={id} step="handOver" patientPath={patientPath} />
      <CopyHeading id={id} title="Hand over" guide={guide} />
      {isCodeUnknown && <UnknownCodeNotice versionNumber={guide.versionNumber} />}
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <Panel aria-labelledby="ready-heading">
            <h2 id="ready-heading" className="text-lg font-semibold">
              Ready to give
            </h2>
            <Image
              src={guide.qrCode}
              alt="QR code for this copy"
              width={QR_CODE_PX}
              height={QR_CODE_PX}
              loading="eager"
              className="mx-auto mt-2 rounded-lg border"
            />
            {endsAt && <WorksUntil endsAt={endsAt} />}
            <div className="mt-4 flex flex-wrap justify-center gap-3">
              <PrintCopyButton patientPath={patientPath} />
              <Button asChild variant="outline" size="lg" className="h-12 text-base">
                <Link href={patientPath}>
                  <Smartphone aria-hidden />
                  Open the patient page
                </Link>
              </Button>
            </div>
            <div className="mt-5 border-t pt-4">
              <p className="text-sm text-gray-700 wrap-anywhere">{howToOpen(guide.patientUrl)}</p>
              <CopyLinkButton link={guide.patientUrl} />
            </div>
          </Panel>
          <Panel aria-labelledby="copy-heading">
            <ThisCopy id={id} copy={copy} />
          </Panel>
        </div>
        <Panel aria-labelledby="questions-heading">
          <ThreeQuestions teachBack={teachBack} />
        </Panel>
      </div>
    </>
  );
}
