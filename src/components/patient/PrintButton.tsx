'use client';

import { Printer } from 'lucide-react';
import { outlineButtonClass } from './buttonStyles';

export function PrintButton() {
  return (
    <button type="button" onClick={() => window.print()} className={outlineButtonClass}>
      <Printer className="h-4 w-4" aria-hidden />
      Print
    </button>
  );
}
