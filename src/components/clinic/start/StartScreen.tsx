'use client';

import { useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { PasteSheetPanel } from './PasteSheetPanel';
import { SampleSheetPanel } from './SampleSheetPanel';

export function StartScreen() {
  const router = useRouter();
  const openReview = useCallback((id: string) => router.push(`/guides/${id}/review`), [router]);

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-bold text-balance sm:text-3xl">
        Check the recovery sheet you give patients
      </h1>
      <p className="mt-3 text-gray-700">
        See what is missing, vague, contradictory or without a published source. The checks compare
        wording and numbers. They don’t judge medical advice.
      </p>
      <div className="mt-6 space-y-6">
        <SampleSheetPanel onCreated={openReview} />
        <PasteSheetPanel onCreated={openReview} />
      </div>
    </div>
  );
}
