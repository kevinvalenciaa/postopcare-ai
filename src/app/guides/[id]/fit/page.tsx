import type { Metadata } from 'next';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { GuideHasEnded } from '@/components/clinic/GuideHasEnded';
import { FitScreen } from '@/components/clinic/copy/FitScreen';
import { NothingToHandOver } from '@/components/clinic/copy/NothingToHandOver';
import { codeIn, CopyParams } from '@/lib/copyAddress';
import { loadGuideCopy } from '@/lib/loadGuideCopy';

export const metadata: Metadata = {
  title: 'Fit to the patient',
  robots: { index: false },
};

interface FitPageProps {
  params: Promise<{ id: string }>;
  searchParams: Promise<CopyParams>;
}

export default async function FitPage({ params, searchParams }: FitPageProps) {
  const { id } = await params;
  const copy = await loadGuideCopy(id, codeIn(await searchParams));
  if (copy === 'ended') return <GuideHasEnded />;
  if (copy === null) return <NothingToHandOver id={id} />;
  return (
    <ClinicPage>
      <FitScreen id={id} copy={copy} />
    </ClinicPage>
  );
}
