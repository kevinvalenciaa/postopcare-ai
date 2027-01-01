import Link from 'next/link';
import { MessagePage } from './MessagePage';

export function EndedNotice() {
  return (
    <MessagePage>
      This demo guide has ended. If you have questions after a surgery, call your clinic. In an
      emergency, call 911.
      <span className="mt-3 block text-base font-normal text-gray-700">
        It was made in a public demo, where a guide is only shown for a day.{' '}
        <Link href="/" className="text-blue-700 underline">
          Make a new one or open an example
        </Link>
      </span>
    </MessagePage>
  );
}
