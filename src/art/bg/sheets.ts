// All hi-res area art (see tools/art/gen_caverns.py, gen_forest.py, gen_volcano.py).
import { CAVERNS_IMAGES, CAVERNS_SHEETS } from './caverns';
import { FOREST_IMAGES, FOREST_SHEETS } from './forest';
import { VOLCANO_IMAGES, VOLCANO_SHEETS } from './volcano';

/** Sheets of square frames (24 px, shown at 2x = one map tile). */
export const BG_SHEETS: { key: string; url: string; size: number }[] = [...CAVERNS_SHEETS, ...FOREST_SHEETS, ...VOLCANO_SHEETS];

/** Single images. */
export const BG_IMAGES: { key: string; url: string }[] = [...CAVERNS_IMAGES, ...FOREST_IMAGES, ...VOLCANO_IMAGES];
