// Shapes for "How many sides / corners?" questions. In the question it is just
// a picture; in the teacher's help each side (or corner) has a dot to tap, and
// it lights up and gets a number, so the child counts them by tracing.
import Phaser from 'phaser';
import type { ShapeId } from '../questions/types';
import { sfx } from '../audio/audio';
import { tr } from '../i18n';
import { txt } from './widgets';

/** Corner points of a shape around (cx, cy), about r big. */
export function shapePoints(id: ShapeId, cx: number, cy: number, r: number): { x: number; y: number }[] {
  if (id === 'circle') return [];
  if (id === 'sq') return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => ({ x: cx + x * r * 0.8, y: cy + y * r * 0.8 }));
  if (id === 'rect') return [[-1.3, -0.75], [1.3, -0.75], [1.3, 0.75], [-1.3, 0.75]].map(([x, y]) => ({ x: cx + x * r * 0.85, y: cy + y * r * 0.85 }));
  const n = { tri: 3, pent: 5, hex: 6, oct: 8 }[id];
  // Pointing up for odd shapes, a flat bottom for even ones.
  const start = n % 2 ? -Math.PI / 2 : -Math.PI / 2 + Math.PI / n;
  const pts = Array.from({ length: n }, (_x, i) => {
    const a = start + (i * 2 * Math.PI) / n;
    return { x: cx + Math.cos(a) * r, y: cy + Math.sin(a) * r };
  });
  // Nudge the triangle down so it looks centered.
  return id === 'tri' ? pts.map((p) => ({ x: p.x, y: p.y + r * 0.2 })) : pts;
}

function outline(g: Phaser.GameObjects.Graphics, id: ShapeId, cx: number, cy: number, r: number) {
  g.fillStyle(0x7fd3ff, 0.25).lineStyle(4, 0xffffff, 1);
  if (id === 'circle') {
    g.fillCircle(cx, cy, r).strokeCircle(cx, cy, r);
    return;
  }
  const pts = shapePoints(id, cx, cy, r);
  g.fillPoints(pts, true).strokePoints(pts, true, true);
}

/** Just the picture. */
export function drawShape(scene: Phaser.Scene, c: Phaser.GameObjects.Container, id: ShapeId, cx: number, cy: number, r: number) {
  const g = scene.add.graphics();
  outline(g, id, cx, cy, r);
  c.add(g);
}

/** The picture with a dot on every side (or corner) to tap and count. */
export function traceShape(scene: Phaser.Scene, c: Phaser.GameObjects.Container, id: ShapeId, count: 'sides' | 'corners', cx: number, cy: number, r: number) {
  drawShape(scene, c, id, cx, cy, r);
  const hint = txt(scene, cx, cy + r + 26, '', 17, '#ffe9a0', { align: 'center' }).setOrigin(0.5);
  c.add(hint);
  if (id === 'circle') {
    hint.setText(tr('A circle is round: no straight sides and no corners.'));
    return;
  }
  const pts = shapePoints(id, cx, cy, r);
  const n = pts.length;
  hint.setText(count === 'sides' ? tr('Tap each yellow dot to count the sides!') : tr('Tap each yellow dot to count the corners!'));
  const lit = scene.add.graphics();
  c.add(lit);
  let counted = 0;
  pts.forEach((p, i) => {
    const q = pts[(i + 1) % n];
    const at = count === 'sides' ? { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 } : p;
    const dot = scene.add.circle(at.x, at.y, 15, 0xffd24a).setStrokeStyle(3, 0x120a1c).setInteractive({ useHandCursor: true });
    c.add(dot);
    scene.tweens.add({ targets: dot, scale: 1.2, duration: 500, yoyo: true, repeat: -1, delay: i * 120 });
    dot.once('pointerup', () => {
      counted++;
      sfx('click');
      scene.tweens.killTweensOf(dot);
      dot.setScale(1).setFillStyle(0x5ef07a).disableInteractive();
      if (count === 'sides') lit.lineStyle(9, 0x5ef07a, 1).lineBetween(p.x, p.y, q.x, q.y);
      else lit.fillStyle(0x5ef07a, 1).fillCircle(p.x, p.y, 10);
      const label = txt(scene, at.x, at.y, `${counted}`, 16, '#120a1c').setOrigin(0.5);
      c.add(label);
      if (counted === n) {
        sfx('correct');
        hint.setText(count === 'sides' ? tr('You counted all the sides!') : tr('You counted all the corners!'));
      }
    });
  });
}
