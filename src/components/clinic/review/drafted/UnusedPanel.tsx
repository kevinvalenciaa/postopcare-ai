import { UnusedPieces } from '@/types/clinicGuide';
import { Panel } from '../../Panel';
import { ExternalLink } from '../../ExternalLink';

/** What the pages also say, so that nothing disappears without a trace. */
export function UnusedPanel({ unused }: { unused: UnusedPieces[] }) {
  if (unused.length === 0) return null;
  return (
    <Panel aria-labelledby="unused-heading">
      <h2 id="unused-heading" className="text-lg font-semibold">
        Not used in the draft
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        No line uses these parts of the pages. A “do not” or a time that is for these patients is
        also a question above, until you answer it. If anything else belongs in the guide, add a line
        for it.
      </p>
      <div className="mt-3 divide-y">
        {unused.map((page) => (
          <UnusedPage key={page.title} page={page} />
        ))}
      </div>
    </Panel>
  );
}

function UnusedPage({ page: { title, credit, link, pieces } }: { page: UnusedPieces }) {
  return (
    <details>
      <summary className="cursor-pointer py-3 font-medium wrap-anywhere text-blue-800">
        {title} ({pieces.length})
      </summary>
      <ul className="list-disc space-y-1 pl-5 text-sm">
        {pieces.map((piece, index) => (
          <li key={index} className="whitespace-pre-line wrap-anywhere">
            {piece}
          </li>
        ))}
      </ul>
      <p className="my-3 text-sm text-gray-700 wrap-anywhere">
        {credit} {link && <ExternalLink href={link}>Open the page</ExternalLink>}
      </p>
    </details>
  );
}
