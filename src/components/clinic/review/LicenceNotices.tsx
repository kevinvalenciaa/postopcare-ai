import { Passage } from '@/types/clinicGuide';
import { ExternalLink } from './ExternalLink';

/** The sentence that each source's licence asks for, once for the whole page. */
export function LicenceNotices({ passages }: { passages: Passage[] }) {
  const links = new Map(passages.map((passage) => [passage.licenceNotice, passage.licenceLink]));
  const notices = [...links].filter(([notice]) => notice !== null);
  if (notices.length === 0) return null;

  return (
    <ul aria-label="Licences" className="mt-6 space-y-1 text-sm text-gray-700">
      {notices.map(([notice, link]) => (
        <li key={notice} className="wrap-anywhere">
          {link ? <ExternalLink href={link}>{notice}</ExternalLink> : notice}
        </li>
      ))}
    </ul>
  );
}
