'use client';

import { Button } from '@/components/ui/button';
import { ClinicMessage } from '@/components/clinic/ClinicMessage';

export default function ReviewPageError() {
  return (
    <ClinicMessage title="We can’t load this guide right now">
      <p>It is still saved.</p>
      <Button className="mt-4 h-11" onClick={() => window.location.reload()}>
        Try again
      </Button>
    </ClinicMessage>
  );
}
