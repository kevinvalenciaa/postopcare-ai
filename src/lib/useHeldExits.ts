import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';

/** The part of the browser's Navigation API used here. TypeScript has no types for it yet. */
interface PageNavigation extends EventTarget {
  traverseTo: (key: string) => void;
}

interface NavigateEvent extends Event {
  navigationType: 'push' | 'replace' | 'reload' | 'traverse';
  destination: { key: string; url: string; sameDocument: boolean };
}

type Exit = () => void;

/**
 * While `isHeld`, stops every way out of this page. The browser itself asks about a reload or a
 * closed tab. For the app's links and the Back button, `exit` is what to call if the person does
 * want to leave.
 */
export function useHeldExits(isHeld: boolean) {
  const router = useRouter();
  const [exit, setExit] = useState<Exit | null>(null);
  const isLeaving = useRef(false);

  useEffect(() => {
    if (!isHeld) return;

    function hold(event: Event, next: Exit) {
      if (isLeaving.current || !event.cancelable) return;
      event.preventDefault();
      setExit(() => () => {
        isLeaving.current = true;
        next();
      });
    }

    function holdUnload(event: BeforeUnloadEvent) {
      if (!isLeaving.current) event.preventDefault();
    }

    function holdLink(event: MouseEvent) {
      const link = event.target instanceof Element ? event.target.closest('a') : null;
      if (!link || !opensHere(link, event) || !isAnotherPage(link.href)) return;
      hold(event, () => router.push(link.href));
    }

    function holdBackButton(event: Event) {
      const { navigationType, destination } = event as NavigateEvent;
      // The browser asks by itself about a page that has to be loaded again.
      if (navigationType !== 'traverse' || !destination.sameDocument) return;
      if (isAnotherPage(destination.url)) {
        hold(event, () => pageNavigation()?.traverseTo(destination.key));
      }
    }

    window.addEventListener('beforeunload', holdUnload);
    document.addEventListener('click', holdLink, { capture: true }); // before the link's own handler
    pageNavigation()?.addEventListener('navigate', holdBackButton);
    return () => {
      window.removeEventListener('beforeunload', holdUnload);
      document.removeEventListener('click', holdLink, { capture: true });
      pageNavigation()?.removeEventListener('navigate', holdBackButton);
      setExit(null); // or the question would come back with the next word that is typed
    };
  }, [isHeld, router]);

  return { exit, stay: () => setExit(null) };
}

/** Missing in older browsers. There, the Back button leaves without a question. */
function pageNavigation(): PageNavigation | undefined {
  return (window as Window & { navigation?: PageNavigation }).navigation;
}

function opensHere(link: HTMLAnchorElement, event: MouseEvent): boolean {
  const asksForNewTab = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
  return !asksForNewTab && ['', '_self'].includes(link.target);
}

/** Of this app. The browser asks by itself before it goes to another site. */
function isAnotherPage(address: string): boolean {
  const { origin, pathname } = new URL(address);
  return origin === window.location.origin && pathname !== window.location.pathname;
}
