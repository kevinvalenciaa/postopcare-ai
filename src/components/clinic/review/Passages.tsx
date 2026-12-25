import { Passage } from '@/types/clinicGuide';
import { Tag } from './Tag';

const SHOWN_AT_FIRST = 2;

/** What the published sources say, word for word. */
export function Passages({ passages }: { passages: Passage[] }) {
  if (passages.length === 0) {
    return <p className="mt-4 text-sm text-gray-700">No published source we have covers this.</p>;
  }
  const more = passages.slice(SHOWN_AT_FIRST);

  return (
    <>
      <h4 className="mt-4 text-sm font-semibold">What published sources say</h4>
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
        <li key={`${passage.link}${passage.text}`} className="rounded-lg bg-gray-100 p-3">
          <blockquote className="whitespace-pre-line wrap-anywhere">“{passage.text}”</blockquote>
          <Credit passage={passage} />
        </li>
      ))}
    </ul>
  );
}

function Credit({ passage }: { passage: Passage }) {
  return (
    <div className="mt-2 text-sm text-gray-700">
      {passage.isOverdue && (
        <p className="mb-1">
          <Tag tone="amber">Out of date</Tag> Its publisher should have checked it again by now.
        </p>
      )}
      <p className="wrap-anywhere">
        {passage.credit}{' '}
        {passage.link && <ExternalLink href={passage.link}>{passage.title}</ExternalLink>}
      </p>
      {passage.licenceNotice && (
        <p className="wrap-anywhere">
          {passage.licenceLink ? (
            <ExternalLink href={passage.licenceLink}>{passage.licenceNotice}</ExternalLink>
          ) : (
            passage.licenceNotice
          )}
        </p>
      )}
    </div>
  );
}

function ExternalLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="text-blue-800 underline">
      {children}
    </a>
  );
}
