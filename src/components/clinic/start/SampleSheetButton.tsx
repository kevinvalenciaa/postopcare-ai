'use client';

import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { createSampleGuide } from '@/lib/clinicApi';
import { FailureNotice } from '../FailureNotice';
import { useOpenNewGuide } from './useOpenNewGuide';

export function SampleSheetButton() {
  const openNewGuide = useOpenNewGuide();
  const [isOpening, setIsOpening] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function openSample() {
    setIsOpening(true);
    setFailure(null);
    try {
      openNewGuide(await createSampleGuide());
    } catch (error) {
      setFailure((error as Error).message);
      setIsOpening(false);
    }
  }

  return (
    <>
      <Button
        type="button"
        variant="outline"
        size="lg"
        className="mt-3 h-12 text-base"
        onClick={openSample}
        disabled={isOpening}
      >
        {isOpening && <Loader2 className="animate-spin" aria-hidden />}
        Try the sample sheet
      </Button>
      {failure && (
        <FailureNotice title="We couldn’t open the sample" onRetry={openSample}>
          {failure}
        </FailureNotice>
      )}
    </>
  );
}
