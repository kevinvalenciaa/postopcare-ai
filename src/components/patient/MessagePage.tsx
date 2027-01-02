import { Phone } from 'lucide-react';

interface MessagePageProps {
  banner?: React.ReactNode;
  children: React.ReactNode;
  /** What the reader can do here, shown below the message. */
  action?: React.ReactNode;
}

/** A page with one message, for a link that can't show a guide. */
export function MessagePage({ banner, children, action }: MessagePageProps) {
  return (
    <main className="min-h-screen bg-gray-50 print:bg-white">
      {banner}
      <div className="mx-auto flex max-w-xl flex-col items-center px-4 py-16 text-center">
        <Phone className="h-12 w-12 text-blue-600" aria-hidden />
        <h1 className="mt-6 text-xl leading-relaxed font-semibold text-gray-900">{children}</h1>
        {action}
      </div>
    </main>
  );
}
