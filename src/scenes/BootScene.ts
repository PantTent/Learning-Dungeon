import Phaser from 'phaser';
import { buildTextures } from '../art/textures';
import { makeFxAnims, preloadFx } from '../battle/fx';

export class BootScene extends Phaser.Scene {
  constructor() {
    super('Boot');
  }

  preload() {
    // Spell effect sprite sheets (if one fails to load, battles use the old effects).
    preloadFx(this);
  }

  create() {
    buildTextures(this);
    makeFxAnims(this);
    this.scene.start('Hub');
  }
}
