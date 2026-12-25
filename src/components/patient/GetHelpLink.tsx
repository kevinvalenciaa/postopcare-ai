import { Phone } from 'lucide-react';

/** Stays in view while the patient scrolls. */
export function GetHelpLink() {
  return (
    <div className="sticky top-0 z-10 -mx-4 -mt-2 mb-2 bg-gray-50 px-4 py-2">
      <a
        href="#help"
        className="flex min-h-14 items-center justify-center gap-3 rounded-xl bg-red-700 px-4 text-lg font-bold text-white hover:bg-red-800"
      >
        <Phone className="h-5 w-5" aria-hidden />
        Get help
      </a>
    </div>
  );
}
