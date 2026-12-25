import Phaser from 'phaser';
import { cycleSoundMode, sfx, soundModeLabel } from '../audio/audio';
import { COUNTRIES, LANGS, countryName, fmtNum, getCountry, getLang, getUnits, setCountry, setLang, tr, type Country } from '../i18n';

export const W = 960;
export const H = 540;

export const C = {
  bg: 0x14101e,
  panel: 0x231c33,
  panelLight: 0x2f2645,
  border: 0x5b4a82,
  gold: 0xffd24a,
  text: '#f2ecff',
  dim: '#a99cc8',
  good: '#5ef07a',
  bad: '#ff6b6b',
  hp: 0xe0404a,
  mp: 0x3f7cf0,
  xp: 0xb26bff,
};

export const FONT = '"Trebuchet MS", "Segoe UI", Roboto, Verdana, sans-serif';

export function txt(
  scene: Phaser.Scene,
  x: number,
  y: number,
  s: string,
  size = 20,
  color = C.text,
  style: Phaser.Types.GameObjects.Text.TextStyle = {},
): Phaser.GameObjects.Text {
  return scene.add
    .text(x, y, s, {
      fontFamily: FONT,
      fontSize: `${size}px`,
      color,
      stroke: '#0b0812',
      strokeThickness: Math.max(2, Math.round(size / 7)),
      ...style,
    })
    .setResolution(2);
}

export function panel(scene: Phaser.Scene, x: number, y: number, w: number, h: number, fill = C.panel, border = C.border) {
  const g = scene.add.graphics();
  g.fillStyle(0x000000, 0.35).fillRoundedRect(x + 3, y + 4, w, h, 12);
  g.fillStyle(fill, 0.97).fillRoundedRect(x, y, w, h, 12);
  g.lineStyle(3, border, 1).strokeRoundedRect(x, y, w, h, 12);
  return g;
}

export interface Button extends Phaser.GameObjects.Container {
  setEnabled(on: boolean): Button;
  label: Phaser.GameObjects.Text;
}

export function button(
  scene: Phaser.Scene,
  x: number,
  y: number,
  w: number,
  h: number,
  label: string,
  onClick: () => void,
  opts: { color?: number; size?: number; textColor?: string } = {},
): Button {
  const color = opts.color ?? 0x4b3a78;
  const c = scene.add.container(x, y) as Button;
  const g = scene.add.graphics();
  const draw = (fill: number, alpha = 1) => {
    g.clear();
    g.fillStyle(0x000000, 0.4).fillRoundedRect(-w / 2 + 2, -h / 2 + 4, w, h, 10);
    g.fillStyle(fill, alpha).fillRoundedRect(-w / 2, -h / 2, w, h, 10);
    g.fillStyle(0xffffff, 0.12 * alpha).fillRoundedRect(-w / 2 + 3, -h / 2 + 3, w - 6, h / 2 - 3, 8);
    g.lineStyle(2, 0xffffff, 0.25 * alpha).strokeRoundedRect(-w / 2, -h / 2, w, h, 10);
  };
  draw(color);
  const t = txt(scene, 0, 0, label, opts.size ?? 22, opts.textColor ?? C.text).setOrigin(0.5);
  t.setWordWrapWidth(w - 12);
  t.setAlign('center');
  c.add([g, t]);
  c.label = t;
  c.setSize(w, h);
  c.setInteractive({ useHandCursor: true });
  let enabled = true;
  c.on('pointerdown', () => enabled && c.setScale(0.95));
  c.on('pointerout', () => c.setScale(1));
  c.on('pointerup', () => {
    c.setScale(1);
    if (enabled) {
      sfx('click');
      onClick();
    }
  });
  c.setEnabled = (on: boolean) => {
    enabled = on;
    draw(on ? color : 0x3a3448, on ? 1 : 0.8);
    t.setAlpha(on ? 1 : 0.5);
    return c;
  };
  return c;
}

export class Bar {
  private g: Phaser.GameObjects.Graphics;
  private label?: Phaser.GameObjects.Text;
  private shown = 1;

  constructor(
    private scene: Phaser.Scene,
    private x: number,
    private y: number,
    private w: number,
    private h: number,
    private color: number,
    withLabel = true,
  ) {
    this.g = scene.add.graphics();
    if (withLabel) this.label = txt(scene, x + w / 2, y + h / 2, '', Math.max(12, h - 4)).setOrigin(0.5);
  }

  set(value: number, max: number, animate = true) {
    const target = max > 0 ? Phaser.Math.Clamp(value / max, 0, 1) : 0;
    this.label?.setText(`${fmtNum(Math.max(0, Math.round(value)))} / ${fmtNum(Math.round(max))}`);
    if (!animate) {
      this.shown = target;
      this.draw();
      return;
    }
    this.scene.tweens.addCounter({
      from: this.shown,
      to: target,
      duration: 350,
      onUpdate: (tw) => {
        this.shown = tw.getValue() ?? target;
        this.draw();
      },
    });
  }

  private draw() {
    const { g, x, y, w, h } = this;
    g.clear();
    g.fillStyle(0x0b0812, 0.9).fillRoundedRect(x - 2, y - 2, w + 4, h + 4, 5);
    g.fillStyle(0x3a2f50, 1).fillRoundedRect(x, y, w, h, 4);
    if (this.shown > 0) {
      g.fillStyle(this.color, 1).fillRoundedRect(x, y, Math.max(6, w * this.shown), h, 4);
      g.fillStyle(0xffffff, 0.22).fillRect(x + 2, y + 2, Math.max(2, w * this.shown - 4), h / 3);
    }
  }

  pin() {
    this.g.setScrollFactor(0);
    this.label?.setScrollFactor(0);
    return this;
  }

  setDepth(d: number) {
    this.g.setDepth(d);
    this.label?.setDepth(d + 1);
    return this;
  }

  destroy() {
    this.g.destroy();
    this.label?.destroy();
  }
}

/** Quick floating message in the middle of the screen. */
export function toast(scene: Phaser.Scene, message: string, color = C.text) {
  const t = txt(scene, W / 2, H / 2 - 120, message, 26, color).setOrigin(0.5).setDepth(5000).setScrollFactor(0);
  scene.tweens.add({ targets: t, y: t.y - 40, alpha: 0, delay: 1100, duration: 600, onComplete: () => t.destroy() });
}

/** Pixel sprite scaled up, keeping crisp edges. */
export function sprite(scene: Phaser.Scene, x: number, y: number, key: string, scale = 4) {
  return scene.add.image(x, y, key).setScale(scale);
}

/** Button that cycles Sound ON -> Music OFF -> Sound OFF. */
export function soundButton(scene: Phaser.Scene, x: number, y: number, w = 120, h = 50): Button {
  const b = button(scene, x, y, w, h, soundModeLabel(), () => b.label.setText(soundModeLabel(cycleSoundMode())), { size: 15, color: 0x2e4a5a });
  return b;
}

/** The Union Jack in the box (l, t, w, h). */
function unionJack(g: Phaser.GameObjects.Graphics, l: number, t: number, w: number, h: number) {
  const r = l + w;
  const b = t + h;
  const V = (x: number, y: number) => new Phaser.Math.Vector2(x, y);
  // A diagonal band from corner to corner, kept inside the box.
  const band = (a: number, color: number) => {
    const a2 = (a * h) / w;
    g.fillStyle(color, 1);
    g.fillPoints([V(l, t), V(l + a, t), V(r, b - a2), V(r, b), V(r - a, b), V(l, t + a2)], true);
    g.fillPoints([V(r, t), V(r, t + a2), V(l + a, b), V(l, b), V(l, b - a2), V(r - a, t)], true);
  };
  g.fillStyle(0x1f3a8a, 1).fillRect(l, t, w, h);
  band(w * 0.11, 0xffffff);
  band(w * 0.045, 0xc8202e);
  g.fillStyle(0xffffff, 1).fillRect(l, t + h * 0.36, w, h * 0.28).fillRect(l + w * 0.41, t, w * 0.18, h);
  g.fillStyle(0xc8202e, 1).fillRect(l, t + h * 0.41, w, h * 0.18).fillRect(l + w * 0.445, t, w * 0.11, h);
}

/** A white star with `n` points. */
function star(g: Phaser.GameObjects.Graphics, x: number, y: number, r: number, n: number) {
  const pts: Phaser.Math.Vector2[] = [];
  for (let i = 0; i < n * 2; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / n;
    const rr = i % 2 ? r * 0.45 : r;
    pts.push(new Phaser.Math.Vector2(x + Math.cos(a) * rr, y + Math.sin(a) * rr));
  }
  g.fillStyle(0xffffff, 1).fillPoints(pts, true);
}

/** A little flag drawn with shapes, centred on (x, y), 72 x 44. */
function flag(scene: Phaser.Scene, x: number, y: number, c: Country): Phaser.GameObjects.Graphics {
  const g = scene.add.graphics();
  const w = 72;
  const h = 44;
  const l = x - w / 2;
  const t = y - h / 2;
  if (c === 'us') {
    for (let i = 0; i < 13; i++) g.fillStyle(i % 2 ? 0xffffff : 0xc8202e, 1).fillRect(l, t + (i * h) / 13, w, h / 13 + 0.5);
    g.fillStyle(0x2a3a8a, 1).fillRect(l, t, 30, (h * 7) / 13);
    g.fillStyle(0xffffff, 1);
    for (let r = 0; r < 4; r++) for (let k = 0; k < 5; k++) g.fillRect(l + 3 + k * 5.5 + (r % 2) * 2.5, t + 3 + r * 5.5, 1.6, 1.6);
  } else if (c === 'ca') {
    g.fillStyle(0xd8202e, 1).fillRect(l, t, w, h);
    g.fillStyle(0xffffff, 1).fillRect(l + 18, t, 36, h);
    // The maple leaf.
    const leaf = [[0, -1], [0.15, -0.62], [0.36, -0.74], [0.28, -0.28], [0.6, -0.5], [0.55, -0.28], [0.86, -0.34], [0.7, -0.04], [0.8, 0.06], [0.4, 0.3], [0.46, 0.46],
      [0.06, 0.38], [0.06, 0.82], [-0.06, 0.82], [-0.06, 0.38], [-0.46, 0.46], [-0.4, 0.3], [-0.8, 0.06], [-0.7, -0.04], [-0.86, -0.34], [-0.55, -0.28], [-0.6, -0.5],
      [-0.28, -0.28], [-0.36, -0.74], [-0.15, -0.62]];
    g.fillStyle(0xd8202e, 1).fillPoints(leaf.map(([a, b]) => new Phaser.Math.Vector2(x + a * 15, y + b * 15)), true);
  } else if (c === 'uk') {
    unionJack(g, l, t, w, h);
  } else {
    // Australia: the Union Jack, the big Commonwealth Star and the Southern Cross.
    g.fillStyle(0x1f3a8a, 1).fillRect(l, t, w, h);
    unionJack(g, l, t, w / 2, h / 2);
    star(g, l + w / 4, t + h * 0.75, 5.5, 7);
    star(g, l + w * 0.75, t + h * 0.18, 3, 7);
    star(g, l + w * 0.62, t + h * 0.45, 3, 7);
    star(g, l + w * 0.87, t + h * 0.4, 3, 7);
    star(g, l + w * 0.75, t + h * 0.82, 3.4, 7);
    star(g, l + w * 0.8, t + h * 0.57, 1.8, 5);
  }
  g.lineStyle(2, 0x0b0812, 1).strokeRect(l, t, w, h);
  return g;
}

/**
 * "Where do you live?" window: pick the country (it sets the measuring units
 * and the school program), then a language spoken there. `onChange` runs
 * when something changed (most screens redraw themselves).
 */
export function openPlacePicker(scene: Phaser.Scene, onChange: () => void): void {
  const before = `${getCountry()}:${getLang()}`;
  const root = scene.add.container(0, 0).setDepth(7000).setScrollFactor(0);
  root.add(scene.add.rectangle(0, 0, W, H, 0, 0.72).setOrigin(0).setInteractive());
  const body = scene.add.container(0, 0);
  root.add(body);
  const px = W / 2 - 300;
  const py = 46;
  const pw = 600;
  const ph = 448;
  const draw = () => {
    body.removeAll(true);
    body.add(panel(scene, px, py, pw, ph, 0x1d2a3a, 0x5aa0d0));
    body.add(txt(scene, W / 2, py + 16, tr('Where do you live?'), 26, '#ffd24a').setOrigin(0.5, 0));
    const cw = (pw - 40) / COUNTRIES.length;
    COUNTRIES.forEach((c, i) => {
      const x = px + 20 + cw * (i + 0.5);
      const y = py + 124;
      const on = getCountry() === c.id;
      body.add(button(scene, x, y, cw - 10, 108, '', () => {
        setCountry(c.id);
        sfx('click');
        draw();
      }, { color: on ? 0x2f7a4a : 0x2e3e5a }));
      if (on) body.add(scene.add.graphics().lineStyle(4, C.gold, 1).strokeRoundedRect(x - cw / 2 + 3, y - 56, cw - 6, 112, 12));
      body.add(flag(scene, x, y - 16, c.id));
      const name = txt(scene, x, y + 30, countryName(c.id), 16).setOrigin(0.5);
      for (let size = 16; name.width > cw - 18 && size >= 11; size--) name.setFontSize(size);
      body.add(name);
    });
    const langs = COUNTRIES.find((c) => c.id === getCountry())!.langs;
    body.add(txt(scene, W / 2, py + 204, langs.length > 1 ? tr('Language') : tr('Language: {lang}', { lang: LANGS.find((l) => l.id === langs[0])!.label }), 17, C.dim).setOrigin(0.5, 0));
    if (langs.length > 1) {
      langs.forEach((l, i) => {
        const x = W / 2 + (i - (langs.length - 1) / 2) * 200;
        body.add(button(scene, x, py + 256, 180, 46, LANGS.find((o) => o.id === l)!.label, () => {
          setLang(l);
          sfx('click');
          draw();
        }, { size: 18, color: getLang() === l ? 0x2f7a4a : 0x2e3e5a }));
      });
    }
    const units = getUnits() === 'imperial' ? tr('Units: inches, feet, miles and pounds') : tr('Units: centimetres, metres, kilometres and kilograms');
    body.add(txt(scene, W / 2, py + 300, units, 15, '#bfe4ff').setOrigin(0.5, 0));
    body.add(txt(scene, W / 2, py + 324, {
      us: tr('Questions follow what kids learn in each grade in the United States.'),
      ca: tr('Questions follow what kids learn in each grade in Canada.'),
      uk: tr('Questions follow what kids learn in each grade in the United Kingdom.'),
      au: tr('Questions follow what kids learn in each grade in Australia.'),
    }[getCountry()], 15, '#bfe4ff', { align: 'center', wordWrap: { width: pw - 40 } }).setOrigin(0.5, 0));
    body.add(button(scene, W / 2, py + ph - 42, 170, 50, tr('Done'), () => {
      root.destroy();
      if (`${getCountry()}:${getLang()}` !== before) onChange();
    }, { size: 20, color: 0x2f9a4a }));
  };
  draw();
}

/** "Canada - Français" / "United States - English": opens the country and language window. `onChange` re-renders the screen. */
export function langButton(scene: Phaser.Scene, x: number, y: number, w: number, h: number, onChange: () => void): Button {
  const label = `${countryName()} \u00b7 ${LANGS.find((l) => l.id === getLang())!.label}`;
  const b = button(scene, x, y, w, h, label, () => openPlacePicker(scene, onChange), { size: 15, color: 0x2e5a7a });
  for (let size = 15; b.label.width > w - 12 && size >= 11; size--) b.label.setFontSize(size);
  return b;
}
