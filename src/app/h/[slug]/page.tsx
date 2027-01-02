import type { Metadata } from 'next';
import { headers } from 'next/headers';
import { EndedNotice } from '@/components/patient/EndedNotice';
import { GuideNotLoaded } from '@/components/patient/GuideNotLoaded';
import { PatientGuideView } from '@/components/patient/PatientGuideView';
import { TryAgainNotice } from '@/components/patient/TryAgainNotice';
import { WithdrawnNotice } from '@/components/patient/WithdrawnNotice';
import { codeIn, CopyParams } from '@/lib/copyAddress';
import { titleInOneRow } from '@/lib/guideTitle';
import { loadPatientGuide } from '@/lib/loadPatientGuide';
import { repeatsPrintedHeadings } from '@/lib/repeatedHeadings';

interface PatientPageProps {
  params: Promise<{ slug: string }>;
  searchParams: Promise<CopyParams>;
}

export async function generateMetadata(props: PatientPageProps): Promise<Metadata> {
  const guide = await loadFrom(props);
  return {
    title: guide?.status === 'open' ? titleInOneRow(guide.reader, guide.operationName) : 'Recovery guide',
    description: 'What to do, what to avoid and when to get help.',
    robots: { index: false },
    // Phones turn numbers into links by themselves, and a demo must not dial.
    formatDetection: { telephone: false },
  };
}

export default async function PatientPage(props: PatientPageProps) {
  const { slug } = await props.params;
  const guide = await loadFrom(props);
  if (guide === null) return <GuideNotLoaded />;
  if (guide.status === 'not_loaded') return <TryAgainNotice />;
  if (guide.status === 'ended') return <EndedNotice />;
  if (guide.status === 'withdrawn') return <WithdrawnNotice guide={guide} />;
  const headingsRepeat = repeatsPrintedHeadings((await headers()).get('sec-ch-ua'));
  return <PatientGuideView slug={slug} guide={guide} headingsRepeat={headingsRepeat} />;
}

async function loadFrom({ params, searchParams }: PatientPageProps) {
  const { slug } = await params;
  return loadPatientGuide(slug, codeIn(await searchParams));
}
