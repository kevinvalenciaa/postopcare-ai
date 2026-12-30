import Link from 'next/link';
import { ClinicMessage } from '../ClinicMessage';

/** For the address of a guide that patients can't open. */
export function NothingToHandOver({ id }: { id: string }) {
  return (
    <ClinicMessage title="There is no approved guide here">
      Only an approved guide can go to a patient.{' '}
      <Link href={`/guides/${id}/review`} className="text-blue-800 underline">
        Check and approve it first
      </Link>
      .
    </ClinicMessage>
  );
}
