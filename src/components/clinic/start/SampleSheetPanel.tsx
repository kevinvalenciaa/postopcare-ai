'use client';

import { useState } from 'react';
import { ArrowRight, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { createSampleGuide } from '@/lib/clinicApi';
import { FailureNotice } from '../FailureNotice';
import { Panel } from '../Panel';
import { primaryButtonClass } from '../buttonStyles';

export function SampleSheetPanel({ onCreated }: { onCreated: (id: string) => void }) {
  const [isOpening, setIsOpening] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function openSample() {
    setIsOpening(true);
    setFailure(null);
    try {
      onCreated(await createSampleGuide());
    } catch (error) {
      setFailure((error as Error).message);
      setIsOpening(false);
    }
  }

  return (
    <Panel aria-labelledby="sample-heading" className="border-blue-300 bg-blue-50">
      <h2 id="sample-heading" className="text-lg font-semibold">
        New here? Start with our sample
      </h2>
      <p className="mt-1 text-gray-700">
        A gallbladder surgery sheet with four problems in it. No AI model is used.
      </p>
      <Button
        size="lg"
        className={`mt-4 h-12 w-full text-base sm:w-auto ${primaryButtonClass}`}
        onClick={openSample}
        disabled={isOpening}
      >
        Try the sample sheet
        {isOpening ? <Loader2 className="animate-spin" aria-hidden /> : <ArrowRight aria-hidden />}
      </Button>
      {failure && (
        <FailureNotice title="We couldn’t open the sample" onRetry={openSample}>
          {failure}
        </FailureNotice>
      )}
    </Panel>
  );
}
