'use client';

import { RotateCw } from 'lucide-react';
import { outlineButtonClass } from './buttonStyles';

export function TryAgainButton() {
  return (
    <div className="mt-6 flex w-full max-w-xs">
      <button type="button" onClick={() => window.location.reload()} className={outlineButtonClass}>
        <RotateCw className="h-4 w-4" aria-hidden />
        Try again
      </button>
    </div>
  );
}
