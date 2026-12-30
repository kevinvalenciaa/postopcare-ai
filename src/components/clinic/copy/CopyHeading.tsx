import Link from 'next/link';
import { ChevronLeft } from 'lucide-react';
import { longDate } from '@/lib/longDate';
import { OpenGuide } from '@/types/patientGuide';

interface CopyHeadingProps {
  id: string;
  title: string;
  guide: OpenGuide;
}

export function CopyHeading({ id, title, guide }: CopyHeadingProps) {
  const { operationName, versionNumber, signedByName, signedOn, isDemo } = guide;
  return (
    <>
      <Link
        href={`/guides/${id}/review`}
        className="-ml-1 inline-flex min-h-11 items-center gap-1 text-blue-800 underline"
      >
        <ChevronLeft className="h-5 w-5" aria-hidden />
        Back to the guide
      </Link>
      <h1 className="text-2xl font-bold sm:text-3xl">{title}</h1>
      <p className="mt-2 text-gray-700 wrap-anywhere">
        <strong className="font-semibold text-gray-900">{operationName}.</strong> Version{' '}
        {versionNumber}, signed by {signedByName} on {longDate(signedOn)}.
        {isDemo && ' This is a demo: no clinician reviewed it.'}
      </p>
    </>
  );
}
