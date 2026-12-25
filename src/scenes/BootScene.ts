import Phaser from 'phaser';
import { buildTextures } from '../art/textures';
import { makeFxAnims, preloadFx } from '../battle/fx';
import { preloadCaveArt } from '../battle/caveArt';

export class BootScene extends Phaser.Scene {
  constructor() {
    super('Boot');
  }

  preload() {
    // Spell effect sprite sheets (if one fails to load, battles use the old effects).
    preloadFx(this);
    preloadCaveArt(this);
  }

  create() {
    buildTextures(this);
    makeFxAnims(this);
    this.scene.start('Hub');
  }
}
