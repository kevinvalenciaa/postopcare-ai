'use client';

import { useState } from 'react';
import { Link as LinkIcon } from 'lucide-react';
import { Button } from '@/components/ui/button';

const OUTCOMES = {
  copied: 'Copied.',
  refused: 'This browser didn’t copy it. Select the link above instead.',
};

export function CopyLinkButton({ link }: { link: string }) {
  const [outcome, setOutcome] = useState<keyof typeof OUTCOMES | null>(null);

  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setOutcome('copied');
    } catch {
      setOutcome('refused');
    }
  }

  return (
    <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2">
      <Button type="button" variant="outline" className="h-11 text-base" onClick={copy}>
        <LinkIcon aria-hidden />
        Copy the link
      </Button>
      <p role="status" className="text-gray-700">
        {outcome && OUTCOMES[outcome]}
      </p>
    </div>
  );
}
