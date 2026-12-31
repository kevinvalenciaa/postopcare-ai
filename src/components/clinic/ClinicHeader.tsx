import { Stethoscope } from 'lucide-react';
import { FullLoadLink } from './FullLoadLink';

export function ClinicHeader() {
  return (
    <header className="border-b bg-white">
      <div className="mx-auto max-w-6xl px-4 py-4">
        <FullLoadLink href="/" className="inline-flex items-center gap-3 rounded-lg">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-600">
            <Stethoscope className="h-6 w-6 text-white" aria-hidden />
          </span>
          <span>
            <span className="block text-lg leading-tight font-bold">PostopCare</span>
            <span className="block text-sm text-gray-600">Recovery guides your clinic approves</span>
          </span>
        </FullLoadLink>
      </div>
    </header>
  );
}
