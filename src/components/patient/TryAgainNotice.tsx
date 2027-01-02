import { MessagePage } from './MessagePage';
import { TryAgainButton } from './TryAgainButton';

export function TryAgainNotice() {
  return (
    <MessagePage action={<TryAgainButton />}>
      We can’t load your guide right now. Wait a few seconds, then try again.{' '}
      <span className="mt-3 block text-base font-normal text-gray-700">
        If you need help now, call the number on your printed copy. In an emergency, call 911.
      </span>
    </MessagePage>
  );
}
