import { longDate } from '@/lib/longDate';
import { Passage } from '@/types/clinicGuide';
import { ExternalLink } from '../ExternalLink';
import { MarkedText } from './MarkedText';
import { Tag } from '../Tag';

const SHOWN_AT_FIRST = 2;

/** What the published sources say, word for word. */
export function Passages({ passages }: { passages: Passage[] }) {
  const more = passages.slice(SHOWN_AT_FIRST);

  return (
    <>
      <PassageList passages={passages.slice(0, SHOWN_AT_FIRST)} />
      {more.length > 0 && (
        <details className="mt-3">
          <summary className="cursor-pointer py-1 text-sm font-medium text-blue-800">
            {more.length === 1 ? '1 more passage' : `${more.length} more passages`}
          </summary>
          <PassageList passages={more} />
        </details>
      )}
    </>
  );
}

function PassageList({ passages }: { passages: Passage[] }) {
  return (
    <ul className="mt-2 space-y-2">
      {passages.map((passage) => (
        <li key={`${passage.link}${passage.text}`}>
          <PassageCard passage={passage} />
        </li>
      ))}
    </ul>
  );
}

interface PassageCardProps {
  passage: Passage;
  /** Words to mark. */
  words?: string | null;
}

/** The part about the subject first. The rest is one click away. */
export function PassageCard({ passage, words = null }: PassageCardProps) {
  const isWhole = passage.excerpt.join('') === passage.text;

  return (
    <div className="rounded-lg bg-gray-100 p-3 text-sm">
      {passage.excerpt.map((part) => (
        <blockquote key={part} className="whitespace-pre-line wrap-anywhere not-first:mt-2">
          “<MarkedText text={part} words={words} />”
        </blockquote>
      ))}
      {!isWhole && (
        <details className="mt-1">
          <summary className="cursor-pointer py-1 font-medium text-blue-800">
            Show the whole passage
          </summary>
          <blockquote className="mt-1 whitespace-pre-line wrap-anywhere">
            “{passage.text}”
          </blockquote>
        </details>
      )}
      <PassageCredit passage={passage} />
    </div>
  );
}

/** Where a passage is from. */
export function PassageCredit({ passage }: { passage: Passage }) {
  const { credit, title, link, lastReviewedOn, fetchedOn } = passage;
  return (
    <p className="mt-2 text-sm text-gray-700 wrap-anywhere">
      {passage.isOverdue && (
        <>
          <Tag tone="amber">Past its review date</Tag>{' '}
        </>
      )}
      {credit}{' '}
      {link && (
        <ExternalLink href={link}>{credit.includes(title) ? 'Open the page' : title}</ExternalLink>
      )}{' '}
      {lastReviewedOn ? `Reviewed ${longDate(lastReviewedOn)}.` : `Read ${longDate(fetchedOn)}.`}
    </p>
  );
}
