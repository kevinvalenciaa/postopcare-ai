import { longDate } from '@/lib/longDate';
import { PublishedPage } from '@/types/surgery';
import { ExternalLink } from '../ExternalLink';
import { Tag } from '../Tag';

/** Every page, before anything is made from it. */
export function PublishedPages({ title, pages }: { title: string; pages: PublishedPage[] }) {
  return (
    <section aria-labelledby="pages-heading">
      <h2 id="pages-heading" className="text-lg font-semibold">
        {title}
      </h2>
      {pages.length > 0 ? (
        <ul className="mt-2 divide-y">
          {pages.map((page) => (
            <li key={page.title} className="py-3 wrap-anywhere">
              <PageDetails page={page} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-gray-700">
          Nothing: we have no published source on this surgery. We still look for what is missing,
          vague or contradictory.
        </p>
      )}
    </section>
  );
}

function PageDetails({ page }: { page: PublishedPage }) {
  const { title, publisher, link, licence, lastReviewedOn, fetchedOn, isOverdue } = page;
  return (
    <>
      <p className="font-medium">
        {link ? <ExternalLink href={link}>{title}</ExternalLink> : title}{' '}
        {isOverdue && <Tag tone="amber">Past its review date</Tag>}
      </p>
      <p className="mt-1 text-sm text-gray-700">
        {publisher}.{' '}
        {lastReviewedOn ? `Reviewed ${longDate(lastReviewedOn)}` : `Read ${longDate(fetchedOn)}`}.{' '}
        {licence}.
      </p>
    </>
  );
}
