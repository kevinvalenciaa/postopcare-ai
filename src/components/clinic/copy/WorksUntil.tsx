'use client';

import { useLocalTime } from '@/lib/localTime';

/** For a visitor's guide in the public demo, before its link and QR code reach a patient. */
export function WorksUntil({ endsAt }: { endsAt: string }) {
  const end = useLocalTime(endsAt);
  return (
    <p className="mt-3 text-center text-sm text-balance text-gray-700">
      This is a public demo: the QR code and the link work until{' '}
      {/* The server and the browser may put different spaces into the same time. */}
      <time dateTime={endsAt} suppressHydrationWarning>
        {end}
      </time>
      .
    </p>
  );
}
