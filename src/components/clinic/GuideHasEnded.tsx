import { ClinicMessage } from './ClinicMessage';

export function GuideHasEnded() {
  return (
    <ClinicMessage title="This guide has ended">
      In this public demo, a guide is only shown for a day. On the start page you can make a new
      one, try the sample sheet or open a finished example.
    </ClinicMessage>
  );
}
