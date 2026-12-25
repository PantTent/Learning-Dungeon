// The upgraded Mossfang Caverns look (see tools/art/gen_caverns.py): hi-res
// seamless tiles, glowing mushrooms and crystals, real flames, fog, light
// shafts and a layered battle backdrop. Heroes and monsters stay 8-bit.
import Phaser from 'phaser';
import { BG_IMAGES, BG_SHEETS } from '../art/bg/sheets';
import { FX_SCALE, hasFx } from './fx';

/** Queue the cave art (call from a scene's preload). */
export function preloadCaveArt(scene: Phaser.Scene): void {
  for (const s of BG_SHEETS) if (!scene.textures.exists(s.key)) scene.load.spritesheet(s.key, s.url, { frameWidth: s.size, frameHeight: s.size });
  for (const i of BG_IMAGES) if (!scene.textures.exists(i.key)) scene.load.image(i.key, i.url);
}

export const hasCaveArt = (scene: Phaser.Scene) => scene.textures.exists('cave_floor') && scene.textures.exists('cave_battle');

/** Frames in cave_edges: rim light on rock (left, right, top, bottom), then floor shadows (under a wall, left, right, below). */
export const EDGE = { rimL: 0, rimR: 1, rimT: 2, rimB: 3, aoTop: 4, aoL: 5, aoR: 6, aoB: 7 };
/** Frames in cave_props. */
export const PROP = { mushCyan: 0, mushBlue: 1, crystalA: 2, crystalB: 3, pebbles: 4, bone: 5, bracket: 6, fireRing: 7 };

/** An animated flame (the hi-res fire sprite standing upright), base at (x, y). */
export function flame(scene: Phaser.Scene, x: number, y: number, scale: number, depth: number, startFrame = 0): Phaser.GameObjects.Sprite | undefined {
  if (!hasFx(scene, 'fx_fire_bolt')) return undefined;
  // The bolt's bright head becomes the base of the flame and its tail the tip.
  const f = scene.add.sprite(x, y, 'fx_fire_bolt').setRotation(Math.PI / 2).setOrigin(0.78, 0.5).setScale(scale).setDepth(depth);
  f.play({ key: 'fx_fire_bolt', startFrame: startFrame % 4 });
  scene.tweens.add({ targets: f, scaleY: scale * 1.15, duration: 180 + startFrame * 30, yoyo: true, repeat: -1, ease: 'Sine.InOut' });
  return f;
}

/** Battle backdrop for the caves. */
export function drawCaveBattle(scene: Phaser.Scene, W: number, H: number): void {
  scene.cameras.main.setBackgroundColor(0x120e1c);
  scene.add.image(0, 0, 'cave_battle').setOrigin(0).setScale(2).setDepth(0);
  const shafts = scene.add.image(0, 0, 'cave_shafts').setOrigin(0).setScale(2).setDepth(1).setBlendMode('ADD').setAlpha(0.7);
  scene.tweens.add({ targets: shafts, alpha: 1, duration: 2600, yoyo: true, repeat: -1, ease: 'Sine.InOut' });
  for (const [i, tx] of [150, 480, 810].entries()) {
    flame(scene, tx, 240, FX_SCALE * 0.34, 2, i);
    const glow = scene.add.image(tx, 228, 'glow').setScale(12).setTint(0xffa040).setAlpha(0.28).setBlendMode('ADD').setDepth(1);
    scene.tweens.add({ targets: glow, alpha: 0.42, duration: 450 + i * 70, yoyo: true, repeat: -1 });
  }
  const fog = scene.add.tileSprite(0, 236, W, 150, 'cave_fog').setOrigin(0).setTileScale(2).setAlpha(0.55).setDepth(2);
  scene.tweens.add({ targets: fog, tilePositionX: 256, duration: 30000, repeat: -1 });
  // Dust floating in the light.
  for (let i = 0; i < 24; i++) {
    const d = scene.add.image(Phaser.Math.Between(240, 720), Phaser.Math.Between(40, 380), 'dot').setTint(0xfff0d0).setScale(0.35).setBlendMode('ADD').setDepth(2);
    scene.tweens.add({ targets: d, x: d.x + Phaser.Math.Between(-40, 40), y: d.y + Phaser.Math.Between(20, 70), alpha: { from: 0.05, to: 0.6 }, duration: Phaser.Math.Between(2500, 5000), yoyo: true, repeat: -1 });
  }
  scene.add.image(0, 0, 'cave_vignette').setOrigin(0).setScale(2).setDepth(3);
  void H;
}
