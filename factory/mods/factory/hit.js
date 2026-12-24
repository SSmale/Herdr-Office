// Where desks stand and what a click on them hits; tested by factory/test_hit.py.
// A box is { left, top, w, h } in the scene's 802 x 642 space.

export const UX = 64, UY = 32, VX = -64, VY = 32; // one step along each wall, in the scene
export const DESK = [146, 139]; // drawn size of a desk

// Where n desks stand, as [u, v] steps along the walls: ceil(n/4) rows, the same columns in each, spread over the room.
// The panel shuffles who sits where; the places themselves depend only on n.
export function slotPlaces(n) {
  const rows = Math.ceil(n / 4), cols = Math.ceil(n / rows), places = [];
  for (let r = 0; r < rows; r++) {
    const row = rows === 1 ? 1 : (r * 2) / (rows - 1);
    for (let k = 0; k < cols && places.length < n; k++) { // the last row may stop short
      const col = cols === 1 ? 1.5 : (k * 3) / (cols - 1);
      places.push([0.2 + col * 1.5, 0.85 + row * 1.9]);
    }
  }
  return places;
}

export const seatAt = ([u, v]) => ({ x: 396 + u * UX + v * VX, y: 175 + u * UY + v * VY });

// the picture of a desk seated at x, y
export const deskBox = (x, y) => ({ left: x + 64 - DESK[0], top: y + 62 - DESK[1], w: DESK[0], h: DESK[1] });

const centre = (b) => [b.left + b.w / 2, b.top + b.h / 2];

// One click area per box: as big as the box, but where two overlap each is cut back to the line halfway between their
// centres (across the way they overlap least), so no two areas share a point and a click goes to the nearer centre.
export function hitAreas(boxes) {
  const a = boxes.map((b) => ({ l: b.left, t: b.top, r: b.left + b.w, b: b.top + b.h }));
  const c = boxes.map(centre);
  for (let i = 0; i < a.length; i++) {
    for (let j = i + 1; j < a.length; j++) {
      const ox = Math.min(a[i].r, a[j].r) - Math.max(a[i].l, a[j].l), oy = Math.min(a[i].b, a[j].b) - Math.max(a[i].t, a[j].t);
      if (ox <= 0 || oy <= 0) continue;
      const [lo, hi, k, lk, rk] = ox <= oy ? ["l", "r", 0, "l", "r"] : ["t", "b", 1, "t", "b"];
      const [first, second] = c[i][k] <= c[j][k] ? [i, j] : [j, i];
      const mid = (c[first][k] + c[second][k]) / 2;
      a[first][rk] = Math.min(a[first][rk], mid);
      a[second][lk] = Math.max(a[second][lk], mid);
    }
  }
  return a.map((r) => ({ left: r.l, top: r.t, w: Math.max(0, r.r - r.l), h: Math.max(0, r.b - r.t) }));
}

// Which box a click at x, y lands on, or -1. Areas from hitAreas do not overlap; on an edge the nearer centre wins.
export function hitAt(areas, x, y, centres = areas) {
  let best = -1, dist = Infinity;
  areas.forEach((b, i) => {
    if (x < b.left || x > b.left + b.w || y < b.top || y > b.top + b.h) return;
    const [cx, cy] = centre(centres[i]), d = (cx - x) ** 2 + (cy - y) ** 2;
    if (d < dist) { best = i; dist = d; }
  });
  return best;
}

// a speech bubble sits just above its desk's picture: never over it, so never over a desk in front of it
export const BUBBLE = { w: 200, h: 26 };
export const bubbleBox = (x, y) => ({ left: x - 132, top: deskBox(x, y).top - BUBBLE.h - 1, w: BUBBLE.w, h: BUBBLE.h });

// the building manager's office (UX-035, UX-155): the manager's desk up and right, then the caretaker's, the front desk's and the treasurer's, every sprite the
// size of a floor's desk and standing on a place a floor's desk may (steps u, v along the walls), so none is off the floor
export const OFFICE = [[2.6, 0.9], [0.9, 2.8], [2.9, 3.2], [4.4, 1.8]].map((p) => { const s = seatAt(p); return deskBox(s.x, s.y); });
