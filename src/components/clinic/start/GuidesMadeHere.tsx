'use client';

import { useCallback, useRef } from 'react';
import Link from 'next/link';
import { X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { loadGuideStatus } from '@/lib/clinicApi';
import { GuideMadeHere, removeFromList, useGuidesMadeHere } from '@/lib/guidesMadeHere';
import { longDate } from '@/lib/longDate';
import { GuideStatus } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { Tag, Tone } from '../Tag';
import { SEARCH_FIELD } from './SurgerySearchBox';
import { useLoaded } from './useLoaded';

const STATUS_TAGS: Record<GuideStatus, { tone: Tone; label: string }> = {
  draft: { tone: 'gray', label: 'Draft' },
  published: { tone: 'green', label: 'Approved' },
  gone: { tone: 'amber', label: 'No longer exists' },
  ended: { tone: 'amber', label: 'Ended after a day' },
};

export function GuidesMadeHere() {
  const guides = useGuidesMadeHere();
  const heading = useRef<HTMLHeadingElement>(null);
  if (guides.length === 0) return null;

  function remove(id: string) {
    removeFromList(id);
    const isLast = guides.length === 1;
    (isLast ? document.getElementById(SEARCH_FIELD) : heading.current)?.focus();
  }

  return (
    <Panel aria-labelledby="made-here-heading" className="mt-6">
      <h2 id="made-here-heading" ref={heading} tabIndex={-1} className="text-lg font-semibold">
        Guides made on this computer
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        The last ten, kept in this browser only. Removing one here doesn’t delete the guide.
      </p>
      <ul className="mt-3 divide-y">
        {guides.map((guide) => (
          <GuideRow key={guide.id} guide={guide} onRemove={() => remove(guide.id)} />
        ))}
      </ul>
    </Panel>
  );
}

function GuideRow({ guide, onRemove }: { guide: GuideMadeHere; onRemove: () => void }) {
  const { id, name, madeOn } = guide;
  const load = useCallback(() => loadGuideStatus(id), [id]);
  const { value: status, failure } = useLoaded(load);
  return (
    <li className="flex items-center gap-3 py-2">
      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1">
        {status === 'gone' || status === 'ended' ? (
          <span className="font-medium wrap-anywhere">{name}</span>
        ) : (
          <Link
            href={`/guides/${id}/review`}
            className="inline-flex min-h-11 items-center font-medium text-blue-800 underline wrap-anywhere"
          >
            {name}
          </Link>
        )}
        {status ? (
          <Tag tone={STATUS_TAGS[status].tone}>{STATUS_TAGS[status].label}</Tag>
        ) : (
          <span className="text-sm text-gray-700">
            {failure ? 'We couldn’t check if it is approved' : 'Checking…'}
          </span>
        )}
        <span className="text-sm text-gray-700">{longDate(madeOn)}</span>
      </div>
      <Button
        type="button"
        variant="ghost"
        className="h-11 w-11"
        aria-label={`Remove ${name} from this list`}
        onClick={onRemove}
      >
        <X aria-hidden />
      </Button>
    </li>
  );
}
