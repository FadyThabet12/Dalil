/** Split an answer into text and citation chips. Markers look like [S1] or [S1, S2];
 *  S<n> refers to the source whose rank is n (the backend numbers them identically). */
export type Segment = { kind: "text"; text: string } | { kind: "cite"; ranks: number[] };

const GROUP = /\[\s*(S\d+(?:\s*[,،]\s*S\d+)*)\s*\]/g;

export function splitCitations(answer: string): Segment[] {
  const out: Segment[] = [];
  let last = 0;
  for (const m of answer.matchAll(GROUP)) {
    const idx = m.index ?? 0;
    if (idx > last) out.push({ kind: "text", text: answer.slice(last, idx) });
    out.push({ kind: "cite", ranks: [...m[1].matchAll(/S(\d+)/g)].map((x) => Number(x[1])) });
    last = idx + m[0].length;
  }
  if (last < answer.length) out.push({ kind: "text", text: answer.slice(last) });
  return out;
}
