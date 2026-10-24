// Counting boxes, the scrap paper for the youngest: 20 boxes in two rows of
// ten (with a gap after 5, like a ten frame). For 4 + 3, four boxes are
// already coloured and the child taps 3 more, then counts them all. For
// 12 - 5, the child taps 5 coloured boxes to cross them out.
import Phaser from 'phaser';
import type { Question } from '../questions/types';
import { mathVisual, type MathVisual } from '../questions/visual';
import { twoNumbers } from '../questions/columns';
import { sfx } from '../audio/audio';
import { tr } from '../i18n';
import { H, W, button, txt } from './widgets';

const COUNT = 20;
type Cell = 'empty' | 'given' | 'mine' | 'crossed';

/** Counting boxes are for early-grade sums with small numbers. */
export function boxesFit(q: Question): boolean {
  if (q.subject !== 'math' || !q.topic.startsWith('e-')) return false;
  const v = mathVisual(q.prompt);
  if (v) return v.op === 'add' || v.op === 'sub' || v.op === 'missing';
  // A story problem with two small numbers.
  const two = twoNumbers(q.prompt);
  return !!two && Number(two.a) <= COUNT && Number(two.b) <= COUNT;
}

export class CountingBoxes {
  private root: Phaser.GameObjects.Container;
  private grid?: Phaser.GameObjects.Container;
  private cells: Cell[] = Array.from({ length: COUNT }, () => 'empty');
  private v: MathVisual | null;
  /** Where the boxes start (under the question and the help). */
  private top = 150;

  constructor(
    private scene: Phaser.Scene,
    q: Question,
    private onSubmit: (answer: string) => void,
    private onColumns: () => void,
  ) {
    this.v = mathVisual(q.prompt);
    this.reset();
    this.root = scene.add.container(0, 0).setDepth(3300).setScrollFactor(0);
    this.root.add(scene.add.rectangle(0, 0, W, H, 0x000000, 0.6).setOrigin(0).setInteractive());
    const g = scene.add.graphics();
    g.fillStyle(0x000000, 0.3).fillRoundedRect(84, 26, 800, H - 52, 12);
    g.fillStyle(0xfdfbf2, 1).fillRoundedRect(80, 20, 800, H - 52, 12);
    this.root.add(g);
    const long = q.prompt.length > 40;
    const prompt = txt(scene, W / 2, 32, q.prompt, long ? 17 : 28, '#1a1424', { align: 'center', wordWrap: { width: 740 } }).setOrigin(0.5, 0);
    this.root.add(prompt);
    const help = txt(scene, W / 2, prompt.y + prompt.height + 8, this.help(), 16, '#5a4a7a', { align: 'center', wordWrap: { width: 720 } }).setOrigin(0.5, 0);
    this.root.add(help);
    this.top = Math.max(150, help.y + help.height + 14);
    this.root.add(button(scene, 200, H - 70, 150, 44, tr('Clear'), () => {
      this.reset();
      this.draw();
    }, { size: 17, color: 0x6a5a2a }));
    this.root.add(button(scene, 420, H - 70, 240, 52, tr('Use this number'), () => this.submit(), { size: 20, color: 0x7ac030, textColor: '#1a1424' }));
    this.root.add(button(scene, 640, H - 70, 160, 44, tr('Columns'), () => {
      this.close();
      this.onColumns();
    }, { size: 16, color: 0x5a6a8a }));
    this.root.add(button(scene, 790, H - 70, 100, 44, tr('Close'), () => this.close(), { size: 16, color: 0x7a5a5a }));
    this.draw();
  }

  /** Start with the first number coloured in (for "4 + 3" and "12 - 5"). */
  private reset() {
    const given = this.v ? this.v.a : 0;
    this.cells = this.cells.map((_c, i) => (i < given ? 'given' : 'empty'));
  }

  private help(): string {
    const v = this.v;
    if (!v) return tr('Tap boxes to colour them in. Use them to count!');
    if (v.op === 'add') return tr('{a} boxes are coloured. Tap {b} more boxes, then count them all!', { a: v.a, b: v.b });
    if (v.op === 'missing') return tr('{a} boxes are coloured. Tap boxes until there are {r} coloured. How many did you tap?', { a: v.a, r: v.r });
    return tr('{a} boxes are coloured. Tap {b} of them to take them away. How many are left?', { a: v.a, b: v.b });
  }

  /** The number the boxes show: coloured ones, or (for a missing number) the ones you tapped. */
  private value(): number {
    const mine = this.cells.filter((c) => c === 'mine').length;
    if (this.v?.op === 'missing') return mine;
    return this.cells.filter((c) => c === 'given' || c === 'mine').length;
  }

  private tap(i: number) {
    const c = this.cells[i];
    this.cells[i] = c === 'empty' ? 'mine' : c === 'mine' ? 'empty' : c === 'given' ? 'crossed' : 'given';
    sfx('click');
    this.draw();
  }

  private draw() {
    const { scene } = this;
    this.grid?.destroy();
    const g = scene.add.container(0, 0);
    this.grid = g;
    this.root.add(g);
    const size = 58;
    const gap = 8;
    const extra = 18;
    const width = 10 * size + 9 * gap + extra;
    const x0 = W / 2 - width / 2;
    let n = 0;
    this.cells.forEach((cell, i) => {
      const col = i % 10;
      const row = Math.floor(i / 10);
      const x = x0 + col * (size + gap) + (col >= 5 ? extra : 0);
      const y = this.top + row * (size + gap);
      const fill = cell === 'given' ? 0xffa040 : cell === 'mine' ? 0x4aa8ff : cell === 'crossed' ? 0xf0d8c0 : 0xffffff;
      const r = scene.add.rectangle(x, y, size, size, fill).setOrigin(0).setStrokeStyle(3, 0x1a1424).setInteractive({ useHandCursor: true });
      r.on('pointerup', () => this.tap(i));
      g.add(r);
      if (cell === 'given' || cell === 'mine') {
        n++;
        g.add(txt(scene, x + size / 2, y + size / 2, `${n}`, 20, '#ffffff').setOrigin(0.5).setStroke('#1a1424', 4));
      }
      if (cell === 'crossed') g.add(txt(scene, x + size / 2, y + size / 2, '✕', 36, '#c0392b').setOrigin(0.5));
    });
    const v = this.value();
    const label = this.v?.op === 'missing' ? tr('You tapped: {n}', { n: v }) : this.v?.op === 'sub' ? tr('Left: {n}', { n: v }) : tr('Coloured: {n}', { n: v });
    g.add(txt(scene, W / 2, this.top + 2 * (size + gap) + 30, label, 34, '#1a1424').setOrigin(0.5));
    // A little key for the colours.
    if (this.v) {
      const ky = this.top + 2 * (size + gap) + 74;
      g.add(scene.add.rectangle(W / 2 - 220, ky, 22, 22, 0xffa040).setStrokeStyle(2, 0x1a1424));
      g.add(txt(scene, W / 2 - 202, ky, tr('already there'), 15, '#5a4a7a').setOrigin(0, 0.5));
      g.add(scene.add.rectangle(W / 2 + 40, ky, 22, 22, 0x4aa8ff).setStrokeStyle(2, 0x1a1424));
      g.add(txt(scene, W / 2 + 58, ky, tr('you coloured'), 15, '#5a4a7a').setOrigin(0, 0.5));
    }
  }

  private submit() {
    const v = this.value();
    this.close();
    this.onSubmit(String(v));
  }

  close() {
    this.root.destroy();
  }

  get destroyed() {
    return !this.root.active;
  }
}
