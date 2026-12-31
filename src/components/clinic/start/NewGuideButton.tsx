'use client';

import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { NewGuide } from '@/types/clinicGuide';
import { FailureNotice } from '../FailureNotice';
import { useOpenNewGuide } from './useOpenNewGuide';

interface NewGuideButtonProps {
  create: () => Promise<NewGuide>;
  failureTitle: string;
  children: React.ReactNode;
}

/** Makes a guide that needs no answers first, and opens its review page. */
export function NewGuideButton({ create, failureTitle, children }: NewGuideButtonProps) {
  const openNewGuide = useOpenNewGuide();
  const [isOpening, setIsOpening] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function open() {
    setIsOpening(true);
    setFailure(null);
    try {
      openNewGuide(await create());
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
        className="h-12 text-base"
        onClick={open}
        disabled={isOpening}
      >
        {isOpening && <Loader2 className="animate-spin" aria-hidden />}
        {children}
      </Button>
      {failure && (
        <FailureNotice title={failureTitle} onRetry={open}>
          {failure}
        </FailureNotice>
      )}
    </>
  );
}
