// The upgraded hi-res look for the dungeon areas (see tools/art/gen_caverns.py,
// gen_forest.py and gen_volcano.py): seamless hi-res tiles, decorations, real
// flames, fog or smoke, and layered battle backdrops. Heroes and monsters stay 8-bit.
import Phaser from 'phaser';
import { BG_IMAGES, BG_SHEETS } from '../art/bg/sheets';
import { VOLCANO_GLOW_FRAMES } from '../art/bg/volcano';
import { FX_SCALE, hasFx } from './fx';

export type HdKind = 'caverns' | 'forest' | 'volcano';

/** Queue all the hi-res area art (call from a scene's preload). */
export function preloadHdArt(scene: Phaser.Scene): void {
  for (const s of BG_SHEETS) if (!scene.textures.exists(s.key)) scene.load.spritesheet(s.key, s.url, { frameWidth: s.size, frameHeight: s.size });
  for (const i of BG_IMAGES) if (!scene.textures.exists(i.key)) scene.load.image(i.key, i.url);
}

/** Frames in every *_edges sheet: rim light (left, right, top, bottom), then floor shadows (under a wall, left, right, below). */
export const EDGE = { rimL: 0, rimR: 1, rimT: 2, rimB: 3, aoTop: 4, aoL: 5, aoR: 6, aoB: 7 };

export interface Deco {
  /** Frames of the *_props sheet to pick from. */
  frames: number[];
  /** Chance out of 100 for a tile. */
  chance: number;
  /** Optional glow colour (lights up the dark a little). */
  glow?: number;
  glowR?: number;
}

export interface HdArea {
  /** Texture key prefix: cave, forest, volcano. */
  p: string;
  /** Decorations: right below a wall, next to a wall, and out in the open. */
  deco: { below: Deco; byWall: Deco; open: Deco };
  /** Wall lights (caves): the prop frame and the glow colour. */
  torch?: { prop: number; glow: number };
  /** Prop frame for the camp's fire ring. */
  fireRing: number;
  /** Overlay drifting over the map. */
  overlay: { key: string; alpha: number };
  fireflies?: boolean;
  embers?: boolean;
  /** Floor frames that glow (lava veins). */
  glowFrames?: number[];
}

export const HD_AREAS: Record<HdKind, HdArea> = {
  caverns: {
    p: 'cave',
    deco: { below: { frames: [2, 3], chance: 14, glow: 0xb070ff, glowR: 70 }, byWall: { frames: [0, 1], chance: 10, glow: 0x5af0dc, glowR: 55 }, open: { frames: [4, 4, 4, 5], chance: 9 } },
    torch: { prop: 6, glow: 0xffa040 },
    fireRing: 7,
    overlay: { key: 'cave_fog', alpha: 0.35 },
  },
  forest: {
    p: 'forest',
    deco: { below: { frames: [2, 3, 6], chance: 30 }, byWall: { frames: [4, 5, 2, 6], chance: 14 }, open: { frames: [0, 1, 7, 6, 0, 1], chance: 16 } },
    fireRing: -1,
    overlay: { key: 'forest_dapple', alpha: 0.9 },
    fireflies: true,
  },
  volcano: {
    p: 'volcano',
    deco: { below: { frames: [1, 2], chance: 14, glow: 0xff7a2a, glowR: 50 }, byWall: { frames: [3, 4], chance: 10, glow: 0xff7a2a, glowR: 40 }, open: { frames: [0, 0, 4, 3], chance: 8, glow: 0xff5a1a, glowR: 100 } },
    torch: { prop: 6, glow: 0xff7a2a },
    fireRing: 7,
    overlay: { key: 'volcano_fog', alpha: 0.4 },
    embers: true,
    glowFrames: VOLCANO_GLOW_FRAMES,
  },
};

export const hasHdArt = (scene: Phaser.Scene, kind: HdKind | undefined): kind is HdKind => !!kind && scene.textures.exists(`${HD_AREAS[kind].p}_floor`) && scene.textures.exists(`${HD_AREAS[kind].p}_battle`);

/** An animated flame (the hi-res fire sprite standing upright), base at (x, y). */
export function flame(scene: Phaser.Scene, x: number, y: number, scale: number, depth: number, startFrame = 0): Phaser.GameObjects.Sprite | undefined {
  if (!hasFx(scene, 'fx_fire_bolt')) return undefined;
  // The bolt's bright head becomes the base of the flame and its tail the tip.
  const f = scene.add.sprite(x, y, 'fx_fire_bolt').setRotation(Math.PI / 2).setOrigin(0.78, 0.5).setScale(scale).setDepth(depth);
  f.play({ key: 'fx_fire_bolt', startFrame: startFrame % 4 });
  scene.tweens.add({ targets: f, scaleY: scale * 1.15, duration: 180 + (startFrame % 4) * 30, yoyo: true, repeat: -1, ease: 'Sine.InOut' });
  return f;
}

/** Battle backdrop for an upgraded area. */
export function drawHdBattle(scene: Phaser.Scene, kind: HdKind, W: number): void {
  const a = HD_AREAS[kind];
  scene.cameras.main.setBackgroundColor(kind === 'forest' ? 0x2a5a2a : kind === 'volcano' ? 0x140a0a : 0x120e1c);
  scene.add.image(0, 0, `${a.p}_battle`).setOrigin(0).setScale(2).setDepth(0);
  // Light shafts (caves), sunbeams (forest) or the glow of the lava (volcano), gently pulsing.
  const shafts = scene.add.image(0, 0, `${a.p}_shafts`).setOrigin(0).setScale(2).setDepth(1).setBlendMode('ADD').setAlpha(0.7);
  scene.tweens.add({ targets: shafts, alpha: 1, duration: kind === 'volcano' ? 1300 : 2600, yoyo: true, repeat: -1, ease: 'Sine.InOut' });
  if (a.torch) {
    for (const [i, tx] of [150, 480, 810].entries()) {
      flame(scene, tx, kind === 'volcano' ? 238 : 240, FX_SCALE * (kind === 'volcano' ? 0.42 : 0.34), 2, i);
      const glow = scene.add.image(tx, 228, 'glow').setScale(12).setTint(a.torch.glow).setAlpha(0.28).setBlendMode('ADD').setDepth(1);
      scene.tweens.add({ targets: glow, alpha: 0.42, duration: 450 + i * 70, yoyo: true, repeat: -1 });
    }
  }
  const fog = scene.add.tileSprite(0, kind === 'volcano' ? 140 : 236, W, kind === 'volcano' ? 260 : 150, `${a.p}_fog`).setOrigin(0).setTileScale(2).setAlpha(kind === 'forest' ? 0.6 : 0.55).setDepth(2);
  scene.tweens.add({ targets: fog, tilePositionX: 256, duration: kind === 'volcano' ? 22000 : 30000, repeat: -1 });
  for (let i = 0; i < 26; i++) {
    if (kind === 'volcano') {
      // Embers rising from the lava.
      const e = scene.add.image(Phaser.Math.Between(0, W), Phaser.Math.Between(240, 540), 'dot').setTint(i % 3 ? 0xff7a2a : 0xffd040).setScale(0.45).setBlendMode('ADD').setDepth(2);
      scene.tweens.add({ targets: e, y: e.y - Phaser.Math.Between(120, 260), x: e.x + Phaser.Math.Between(-30, 30), alpha: { from: 0.9, to: 0 }, duration: Phaser.Math.Between(1800, 3600), repeat: -1, delay: Phaser.Math.Between(0, 2500) });
    } else if (kind === 'forest') {
      // Fireflies and floating pollen.
      const f = scene.add.image(Phaser.Math.Between(0, W), Phaser.Math.Between(150, 420), 'dot').setTint(i % 2 ? 0xfff27a : 0xffffff).setScale(0.4).setBlendMode('ADD').setDepth(2);
      scene.tweens.add({ targets: f, x: f.x + Phaser.Math.Between(-50, 50), y: f.y - Phaser.Math.Between(20, 60), alpha: { from: 0.1, to: 0.8 }, duration: Phaser.Math.Between(1500, 3000), yoyo: true, repeat: -1 });
    } else {
      // Dust floating in the light.
      const d = scene.add.image(Phaser.Math.Between(240, 720), Phaser.Math.Between(40, 380), 'dot').setTint(0xfff0d0).setScale(0.35).setBlendMode('ADD').setDepth(2);
      scene.tweens.add({ targets: d, x: d.x + Phaser.Math.Between(-40, 40), y: d.y + Phaser.Math.Between(20, 70), alpha: { from: 0.05, to: 0.6 }, duration: Phaser.Math.Between(2500, 5000), yoyo: true, repeat: -1 });
    }
  }
  scene.add.image(0, 0, `${a.p}_vignette`).setOrigin(0).setScale(2).setDepth(3);
}
