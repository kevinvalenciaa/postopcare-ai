type FullLoadLinkProps = React.ComponentProps<'a'> & { href: string };

/**
 * A link to another page of this app that the browser follows by itself, without `next/link`.
 *
 * It is for links that can be clicked right after a save. Every save calls `router.refresh()`, and
 * a page change by Next right after that sometimes freezes the tab for good.
 */
export function FullLoadLink(props: FullLoadLinkProps) {
  return <a {...props} />;
}
