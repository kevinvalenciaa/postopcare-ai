import type { Metadata } from 'next';
import { ClinicMessage } from '@/components/clinic/ClinicMessage';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { GuideHasEnded } from '@/components/clinic/GuideHasEnded';
import { GuideReviewView } from '@/components/clinic/review/GuideReviewView';
import { loadGuideReview } from '@/lib/loadGuideReview';

export const metadata: Metadata = {
  title: 'Check your guide',
  robots: { index: false },
};

interface ReviewPageProps {
  params: Promise<{ id: string }>;
}

export default async function ReviewPage({ params }: ReviewPageProps) {
  const { id } = await params;
  const review = await loadGuideReview(id);
  if (review === 'ended') return <GuideHasEnded />;
  if (review === null) {
    return (
      <ClinicMessage title="We can’t find this guide">
        Check the address, or start again with your sheet.
      </ClinicMessage>
    );
  }
  return (
    <ClinicPage>
      <GuideReviewView id={id} initial={review} />
    </ClinicPage>
  );
}
