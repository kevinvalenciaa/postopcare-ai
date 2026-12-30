import Link from 'next/link';
import { ClinicPage } from './ClinicPage';

interface ClinicMessageProps {
  title: string;
  children: React.ReactNode;
}

/** A page with one message, for an address that can't show a guide. */
export function ClinicMessage({ title, children }: ClinicMessageProps) {
  return (
    <ClinicPage>
      <h1 className="text-2xl font-bold">{title}</h1>
      <div className="mt-3 text-gray-700">{children}</div>
      <Link href="/" className="mt-6 inline-block text-blue-800 underline">
        Go to the start page
      </Link>
    </ClinicPage>
  );
}
