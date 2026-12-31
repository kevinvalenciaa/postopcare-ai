'use client';

import { useEffect, useRef } from 'react';
import { ShieldAlert } from 'lucide-react';

interface FocusedWarningProps {
  title: string;
  /** What it warns about. It takes the focus again when this changes. */
  about: unknown;
  children: React.ReactNode;
}

/** A question to answer before anything is saved, where a keyboard or screen reader lands on it. */
export function FocusedWarning({ title, about, children }: FocusedWarningProps) {
  const warning = useRef<HTMLDivElement>(null);
  useEffect(() => warning.current?.focus(), [about]);

  return (
    <div
      ref={warning}
      role="alert"
      tabIndex={-1}
      className="mt-6 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <h3 className="flex items-center gap-2 font-semibold">
        <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden />
        {title}
      </h3>
      {children}
    </div>
  );
}
