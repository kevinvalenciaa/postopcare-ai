import Link from 'next/link';
import { CalendarClock } from 'lucide-react';
import { DemoLimit } from '@/types/clinicGuide';
import { SampleButton } from './SampleButton';

/** In the public demo, once this visitor or all of them together have had their live guides. */
export function LimitIsReached({ limit }: { limit: DemoLimit }) {
  return (
    <section
      aria-label="Daily limit"
      className="flex items-start gap-3 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <CalendarClock className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        <p>
          <strong className="font-semibold">Drafting and pasting are off for today.</strong>{' '}
          {limit.reason}
        </p>
        <p className="mt-3">You can still follow a sheet from the check to the patient page:</p>
        <div className="mt-2 text-gray-900">
          <SampleButton />
        </div>
        <p className="mt-3">Or open a finished example:</p>
        <ul className="flex flex-wrap gap-x-6">
          {limit.examples.map(({ operationName, patientSlug }) => (
            <li key={patientSlug}>
              <Link
                href={`/h/${patientSlug}`}
                className="inline-flex min-h-11 items-center text-blue-800 underline"
              >
                {operationName}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
