import Link from 'next/link';
import { fitPath } from '@/lib/copyAddress';
import { titleInOneRow } from '@/lib/guideTitle';
import { Option } from '@/types/clinicGuide';
import { GuideCopy } from '@/types/guideCopy';
import { OPTION_TEXTS } from '../audiences';

/** What staff chose, so that they notice a copy that is for someone else. */
export function ThisCopy({ id, copy }: { id: string; copy: GuideCopy }) {
  const { choices, code, guide } = copy;
  return (
    <>
      <h2 id="copy-heading" className="text-lg font-semibold">
        This copy
      </h2>
      {code === null ? (
        <p className="mt-2 text-gray-700">
          It isn’t fitted to a patient. It has every line of the guide, and a line for some patients
          says for whom it is.
        </p>
      ) : (
        <dl className="mt-2 space-y-2">
          <Fact name="Title">{titleInOneRow(guide.reader, guide.operationName)}</Fact>
          <Fact name="Applies">{named(choices.applying)}</Fact>
          <Fact name="Doesn’t apply, so it is left out">{named(choices.notApplying)}</Fact>
        </dl>
      )}
      <p className="mt-3 flex flex-wrap gap-x-6">
        <FitLink href={fitPath(id, code)}>
          {code === null ? 'Fit it to a patient' : 'Change the choices'}
        </FitLink>
        {code !== null && <FitLink href={fitPath(id)}>Start again for another patient</FitLink>}
      </p>
    </>
  );
}

function named(options: Option[]): string {
  return options.map((option) => OPTION_TEXTS[option].label).join(', ');
}

function Fact({ name, children }: { name: string; children: string }) {
  if (!children) return null;
  return (
    <div>
      <dt className="text-sm text-gray-700">{name}</dt>
      <dd className="font-medium wrap-anywhere">{children}</dd>
    </div>
  );
}

function FitLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="inline-flex min-h-11 items-center text-blue-800 underline">
      {children}
    </Link>
  );
}
