import type { Metadata } from 'next';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { GuideHasEnded } from '@/components/clinic/GuideHasEnded';
import { HandOverScreen } from '@/components/clinic/copy/HandOverScreen';
import { NothingToHandOver } from '@/components/clinic/copy/NothingToHandOver';
import { codeIn, CopyParams } from '@/lib/copyAddress';
import { loadGuideCopy } from '@/lib/loadGuideCopy';

export const metadata: Metadata = {
  title: 'Hand over',
  robots: { index: false },
};

interface HandOverPageProps {
  params: Promise<{ id: string }>;
  searchParams: Promise<CopyParams>;
}

export default async function HandOverPage({ params, searchParams }: HandOverPageProps) {
  const { id } = await params;
  const copy = await loadGuideCopy(id, codeIn(await searchParams));
  if (copy === 'ended') return <GuideHasEnded />;
  if (copy === null) return <NothingToHandOver id={id} />;
  return (
    <ClinicPage>
      <HandOverScreen id={id} copy={copy} />
    </ClinicPage>
  );
}
