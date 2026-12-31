type FullLoadLinkProps = React.ComponentProps<'a'> & { href: string };

/**
 * A link to another page of this app that the browser follows by itself, without `next/link`.
 *
 * It is for links that can be clicked right after a save, when a page change by Next sometimes
 * freezes the tab for good. A full load stops what is still running on the page, so don't use it
 * where a guide may still be being made or saved.
 */
export function FullLoadLink(props: FullLoadLinkProps) {
  return <a {...props} />;
}
