/**
 * Prints another page of this app without opening it. A copy is printed from the patient page
 * itself, so paper and phone can't differ, and a browser that adds the address to the paper adds
 * the patient's link and not the clinic's page, which would let anyone change the guide.
 */
export function printPage(path: string): Promise<void> {
  const frame = document.createElement('iframe');
  frame.className = 'fixed h-0 w-0 border-0';
  frame.inert = true;
  frame.src = path;
  return new Promise((resolve, reject) => {
    frame.addEventListener('load', () => {
      try {
        const page = frame.contentWindow!;
        page.addEventListener('afterprint', () => frame.remove());
        page.print();
        resolve();
      } catch (error) {
        frame.remove(); // the browser shows its own error page there, which can't be printed
        reject(error);
      }
    });
    document.body.append(frame);
  });
}
