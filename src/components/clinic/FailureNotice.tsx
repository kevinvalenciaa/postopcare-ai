'use client';

import { useEffect, useRef } from 'react';
import { CircleAlert } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface FailureNoticeProps {
  title: string;
  /** Empty if the same again can't help. */
  onRetry?: () => void;
  retryLabel?: string;
  children: React.ReactNode;
}

/** Takes the focus, so a keyboard or screen reader user lands on what went wrong. */
export function FailureNotice({
  title,
  onRetry,
  retryLabel = 'Try again',
  children,
}: FailureNoticeProps) {
  const notice = useRef<HTMLDivElement>(null);
  useEffect(() => notice.current?.focus(), []);

  return (
    <div
      ref={notice}
      role="alert"
      tabIndex={-1}
      className="mt-4 rounded-lg border border-red-300 bg-red-50 p-4 text-red-900"
    >
      <p className="flex items-center gap-2 font-semibold">
        <CircleAlert className="h-5 w-5 shrink-0" aria-hidden />
        {title}
      </p>
      <p className="mt-1">{children}</p>
      {onRetry && (
        <Button
          type="button"
          variant="outline"
          className="mt-3 h-11 text-gray-900"
          onClick={onRetry}
        >
          {retryLabel}
        </Button>
      )}
    </div>
  );
}
