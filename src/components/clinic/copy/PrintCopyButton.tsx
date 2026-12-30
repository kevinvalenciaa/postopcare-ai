'use client';

import { useState } from 'react';
import { Printer } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { printPage } from '@/lib/printPage';
import { primaryButtonClass } from '../buttonStyles';

export function PrintCopyButton({ patientPath }: { patientPath: string }) {
  const [isPrinting, setIsPrinting] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);

  async function print() {
    if (isPrinting) return;
    setIsPrinting(true);
    setHasFailed(false);
    await printPage(patientPath).catch(() => setHasFailed(true));
    setIsPrinting(false);
  }

  return (
    <>
      <Button
        type="button"
        size="lg"
        className={`h-12 text-base ${primaryButtonClass}`}
        aria-disabled={isPrinting} // and not disabled, which would lose the keyboard's place
        onClick={print}
      >
        <Printer aria-hidden />
        Print
      </Button>
      <p role="status" className="order-last basis-full text-center text-red-800 empty:hidden">
        {hasFailed && 'It didn’t print. Open the patient page and print it there.'}
      </p>
    </>
  );
}
