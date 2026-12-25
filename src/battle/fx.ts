// Spell effects: hi-res animated sprites (see tools/art/gen_fx.py) for
// projectiles, impacts and ultimates, plus a little "game feel" (hit-stop,
// knockback, a camera punch) to make battles exciting.
import Phaser from 'phaser';
import type { Fx } from '../data/classes';
import { FX_SHEETS } from '../art/fx/sheets';

/** Effects are drawn at twice the heroes' pixel density. */
export const FX_SCALE = 3;

/** Queue the effect sheets (call from a scene's preload). */
export function preloadFx(scene: Phaser.Scene): void {
  for (const s of FX_SHEETS) {
    if (!scene.textures.exists(s.key)) scene.load.spritesheet(s.key, s.url, { frameWidth: s.size, frameHeight: s.size });
  }
}

/** Make one animation per sheet (call once, after loading). */
export function makeFxAnims(scene: Phaser.Scene): void {
  for (const s of FX_SHEETS) {
    if (!scene.textures.exists(s.key) || scene.anims.exists(s.key)) continue;
    scene.anims.create({ key: s.key, frames: scene.anims.generateFrameNumbers(s.key, {}), frameRate: s.fps, repeat: s.loop ? -1 : 0 });
  }
}

export const hasFx = (scene: Phaser.Scene, key: string) => scene.anims.exists(key);

export interface FxOpts {
  scale?: number;
  depth?: number;
  rotation?: number;
  tint?: number;
  flipX?: boolean;
  add?: boolean;
  onDone?: () => void;
}

/** Play a one-shot effect at (x, y); it removes itself when done. */
export function playFx(scene: Phaser.Scene, key: string, x: number, y: number, o: FxOpts = {}): Phaser.GameObjects.Sprite | undefined {
  if (!hasFx(scene, key)) {
    o.onDone?.();
    return undefined;
  }
  const s = scene.add.sprite(x, y, key).setScale(o.scale ?? FX_SCALE).setDepth(o.depth ?? 170).setRotation(o.rotation ?? 0);
  if (o.tint !== undefined) s.setTint(o.tint);
  if (o.flipX) s.setFlipX(true);
  if (o.add) s.setBlendMode(Phaser.BlendModes.ADD);
  s.play(key);
  if (!FX_LOOP.has(key)) {
    s.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => {
      s.destroy();
      o.onDone?.();
    });
  }
  return s;
}

const FX_LOOP = new Set(FX_SHEETS.filter((s) => s.loop).map((s) => s.key));

/** The projectile and impact for each school of magic (undefined = keep the old look). */
export const SCHOOL_FX: Partial<Record<Fx, { bolt?: string; boom: string; big: string; tint?: number }>> = {
  fire: { bolt: 'fx_fire_bolt', boom: 'fx_fire_boom', big: 'fx_big_fire' },
  fel: { bolt: 'fx_fel_bolt', boom: 'fx_fel_boom', big: 'fx_big_fel' },
  frost: { bolt: 'fx_frost_bolt', boom: 'fx_frost_boom', big: 'fx_big_frost' },
  arcane: { bolt: 'fx_arcane_bolt', boom: 'fx_arcane_boom', big: 'fx_big_arcane' },
  shadow: { bolt: 'fx_shadow_bolt', boom: 'fx_shadow_boom', big: 'fx_big_shadow' },
  holy: { bolt: 'fx_holy_bolt', boom: 'fx_holy_boom', big: 'fx_big_holy' },
  nature: { bolt: 'fx_nature_bolt', boom: 'fx_nature_boom', big: 'fx_big_nature' },
  lightning: { boom: 'fx_lightning_boom', big: 'fx_big_lightning' },
  slash: { boom: 'fx_slash', big: 'fx_big_fire', tint: 0xffd0c0 },
  arrow: { boom: 'fx_hit', big: 'fx_big_nature', tint: 0xe8ffc8 },
};

/**
 * Fly an animated bolt from (x0, y0) to (x1, y1), turned to face where it goes.
 * Returns false (and does nothing) if this school has no bolt sprite.
 */
export function flyBolt(scene: Phaser.Scene, fx: Fx, x0: number, y0: number, x1: number, y1: number, ms: number, onHit: () => void, scale = FX_SCALE): boolean {
  const key = SCHOOL_FX[fx]?.bolt;
  if (!key || !hasFx(scene, key)) return false;
  const ang = Phaser.Math.Angle.Between(x0, y0, x1, y1);
  const b = scene.add.sprite(x0, y0, key).setScale(scale * 0.4).setRotation(ang).setDepth(165);
  b.play(key);
  scene.tweens.add({ targets: b, scale, duration: 120, ease: 'Back.Out' });
  scene.tweens.add({
    targets: b,
    x: x1,
    y: y1,
    duration: ms,
    ease: 'Quad.In',
    onComplete: () => {
      b.destroy();
      onHit();
    },
  });
  return true;
}

/**
 * A short freeze when a big hit lands ("hit-stop"), which makes it feel strong.
 * Tweens and animations pause for a moment, then carry on.
 */
export function hitStop(scene: Phaser.Scene, ms: number): void {
  if (ms <= 0) return;
  scene.tweens.timeScale = 0.05;
  scene.anims.globalTimeScale = 0.05;
  setTimeout(() => resetTimeScale(scene), ms);
}

/** Back to normal speed (also called when a battle starts, in case one ended mid-freeze). */
export function resetTimeScale(scene: Phaser.Scene): void {
  if (scene.tweens) scene.tweens.timeScale = 1;
  if (scene.anims) scene.anims.globalTimeScale = 1;
}

/** The camera leans in for a moment (critical hits, ultimates). */
export function cameraPunch(scene: Phaser.Scene, zoom = 1.06, ms = 90): void {
  const cam = scene.cameras.main;
  cam.zoomTo(zoom, ms, Phaser.Math.Easing.Quadratic.Out, true, (_c: Phaser.Cameras.Scene2D.Camera, p: number) => {
    if (p === 1) cam.zoomTo(1, ms * 2.5, Phaser.Math.Easing.Quadratic.InOut, true);
  });
}
