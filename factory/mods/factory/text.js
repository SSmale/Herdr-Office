// Pure helpers for the panel's text boxes; tested by factory/test_panel.py.

// A text area may add a line break on the Enter that sends. `was` and `last` are the box's two latest values
// as the panel saw them, `now` is what it holds at submit. Returns what it held before that break, and where
// the cursor was, or null when Enter added nothing.
export function beforeEnter(was, last, now) {
  const prev = now === last ? was : last;
  let start = 0;
  while (start < prev.length && start < now.length && prev[start] === now[start]) start++;
  let end = 0;
  while (end < prev.length - start && end < now.length - start && prev[prev.length - 1 - end] === now[now.length - 1 - end]) end++;
  if (!/^\n[ \t]*$/.test(now.slice(start, now.length - end))) return null;
  return { text: prev, at: prev.length - end };
}
