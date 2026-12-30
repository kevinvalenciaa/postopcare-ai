'use client';

import { useEffect, useRef } from 'react';
import { FileQuestion } from 'lucide-react';
import { Button } from '@/components/ui/button';

/** Takes the focus, so a keyboard or screen reader user lands on it. */
export function NoSheetWarning({ onUseAnyway }: { onUseAnyway: () => void }) {
  const warning = useRef<HTMLDivElement>(null);
  useEffect(() => warning.current?.focus(), []);

  return (
    <div
      ref={warning}
      role="alert"
      tabIndex={-1}
      className="mt-6 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <p className="flex items-center gap-2 font-semibold">
        <FileQuestion className="h-5 w-5 shrink-0" aria-hidden />
        This doesn’t look like a recovery sheet
      </p>
      <p className="mt-1">
        An AI model read the text and found nothing about recovery after surgery. Nothing was saved.
        Paste the right text, or use this one if the model is wrong.
      </p>
      <Button
        type="button"
        variant="outline"
        className="mt-3 h-11 text-gray-900"
        onClick={onUseAnyway}
      >
        Use it anyway
      </Button>
    </div>
  );
}
