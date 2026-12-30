'use client';

import { useCallback, useEffect, useState } from 'react';
import { loadPasteOptions } from '@/lib/clinicApi';
import { PasteOptions } from '@/types/clinicGuide';
import { FailureNotice } from '../FailureNotice';
import { Panel } from '../Panel';
import { PasteSheetForm } from './PasteSheetForm';

export function PasteSheetPanel({ onCreated }: { onCreated: (id: string) => void }) {
  return (
    <Panel aria-labelledby="paste-heading">
      <h2 id="paste-heading" className="text-lg font-semibold">
        Or paste your own sheet
      </h2>
      <PasteOrWhyNot onCreated={onCreated} />
    </Panel>
  );
}

function PasteOrWhyNot({ onCreated }: { onCreated: (id: string) => void }) {
  const [options, setOptions] = useState<PasteOptions | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const load = useCallback(() => {
    loadPasteOptions().then(setOptions, (error: Error) => setFailure(error.message));
  }, []);
  useEffect(load, [load]);

  function retry() {
    setFailure(null);
    load();
  }

  if (failure) {
    return (
      <FailureNotice title="You can’t paste a sheet right now" onRetry={retry}>
        {failure}
      </FailureNotice>
    );
  }
  if (!options) return <p className="mt-2 text-gray-600">Loading…</p>;
  if (!options.canPaste) return <PastingIsOff />;
  return <PasteSheetForm options={options} onCreated={onCreated} />;
}

function PastingIsOff() {
  return (
    <p className="mt-2 text-gray-700">
      Pasting is off, because this app has no OpenAI key. An AI model sorts a pasted sheet into
      lines, and the key lets the app use it. The sample sheet works without one.
    </p>
  );
}
