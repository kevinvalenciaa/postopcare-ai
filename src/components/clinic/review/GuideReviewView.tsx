'use client';

import { useEffect, useRef } from 'react';
import { GuideReview } from '@/types/clinicGuide';
import { DraftView } from './DraftView';
import { PublishedView } from './PublishedView';
import { ReviewProvider, useReview } from './ReviewContext';
import { GUIDE_HEADING } from './anchors';

export function GuideReviewView({ id, initial }: { id: string; initial: GuideReview }) {
  return (
    <ReviewProvider id={id} initial={initial}>
      <Guide />
    </ReviewProvider>
  );
}

function Guide() {
  const { review, refusal } = useReview();
  return (
    <>
      {refusal && <Refusal reason={refusal} />}
      <h1
        id={GUIDE_HEADING}
        tabIndex={-1}
        className="text-2xl font-bold text-balance wrap-anywhere sm:text-3xl"
      >
        {review.operationName}
      </h1>
      {review.status === 'draft' ? <DraftView /> : <PublishedView review={review} />}
    </>
  );
}

/** The change was made on a guide that is no longer there, such as after one in another tab. */
function Refusal({ reason }: { reason: string }) {
  const notice = useRef<HTMLDivElement>(null);
  useEffect(() => notice.current?.focus(), [reason]);

  return (
    <div
      ref={notice}
      role="alert"
      tabIndex={-1}
      className="mb-6 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <p className="font-semibold">{reason}</p>
      <p className="mt-1">Your last change wasn’t saved. Below is the guide as it is now.</p>
    </div>
  );
}
