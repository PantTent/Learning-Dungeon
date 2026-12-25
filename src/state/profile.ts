import { getClass, growthPerLevel, type ClassDef, type StatKey } from '../data/classes';
import { isTwoHanded, makeItem, slotsFor, starterItem, type BaseType, type Item, type Slot } from '../data/items';
import { AREAS, PLACES } from '../data/areas';
import { activeSetBonus } from '../data/sets';
import {
  defaultLearningSettings,
  newLearningStats,
  upgradeSettings,
  type LearningSettings,
  type LearningStats,
} from '../questions/engine';
import { defaultGrade, fitGrade, type Grade } from '../questions/curriculum';
import { getLang, type Lang } from '../i18n';
import { upgradePotions, type PotionBag } from '../data/potions';
import { uid } from '../util/rng';

export { LEVEL_CAP } from '../data/enemies';
import { LEVEL_CAP } from '../data/enemies';
export const BAG_SIZE = 30;

export interface Profile {
  version: 1;
  id: string;
  name: string;
  classId: string;
  level: number;
  xp: number;
  gold: number;
  hp: number;
  mp: number;
  potions: PotionBag;
  equipped: Partial<Record<Slot, Item>>;
  bag: Item[];
  /** Highest floor reached (0-based). 3 = boss lair unlocked. */
  maxFloor: number;
  bossKills: number;
  /** The 3 spells the hero brings into battle (ids); undefined = newest 3. */
  spells?: string[];
  /** Summoned pet that follows the hero between fights (undefined = none). */
  pet?: PetState;
  /** Ids of bosses beaten at least once (unlocks the next area). */
  bossesBeaten?: string[];
  /** Right answers in a row (3 = power attack ready). Carries over between fights. */
  streak?: number;
  /** Developer hero: everything unlocked and the power attack is always ready. */
  dev?: boolean;
  learning: LearningStats;
  settings: LearningSettings;
  createdAt: number;
  lastPlayed: number;
}

export interface PetState {
  name: string;
  sprite: string;
  hp: number;
  maxHp: number;
  /** Damage multiplier vs. the hero's power. */
  power: number;
}

export interface DerivedStats {
  str: number;
  int: number;
  agi: number;
  sta: number;
  armor: number;
  crit: number;
  maxHp: number;
  maxMp: number;
  power: number;
  weaponDmg: [number, number];
}

export function xpToNext(level: number): number {
  // About 10-18 monsters per level from level 1 up to 20.
  return Math.round(40 + 20 * level ** 1.6);
}

export function newProfile(name: string, classId: string, grade?: Grade, lang: Lang = getLang()): Profile {
  const cls = getClass(classId);
  const p: Profile = {
    version: 1,
    id: uid(),
    name,
    classId,
    level: 1,
    xp: 0,
    gold: 20,
    hp: 1,
    mp: 1,
    potions: { hp1: 3, mp1: 1 },
    equipped: {},
    bag: [],
    maxFloor: 0,
    bossKills: 0,
    streak: 0,
    learning: newLearningStats(),
    settings: { ...defaultLearningSettings(lang), grade: fitGrade(grade ?? defaultGrade(lang), lang), readAloud: lang === 'fr' && (grade ?? 2) <= 2 },
    createdAt: Date.now(),
    lastPlayed: Date.now(),
  };
  p.equipped.mainhand = starterItem(cls.startWeapon);
  if (cls.startOffhand) p.equipped.offhand = starterItem(cls.startOffhand);
  p.equipped.chest = starterItem('chest');
  p.equipped.chest.armor = 3;
  const s = derive(p);
  p.hp = s.maxHp;
  p.mp = s.maxMp;
  return p;
}

/** The secret developer code (stored lightly scrambled so it isn't in plain sight). */
export function isDevCode(code: string): boolean {
  return btoa(code.trim().toLowerCase()) === 'Y2lzY29kb2c=';
}

/**
 * Turn a new hero into a developer hero: max level, the best (Mythic) gear in
 * every slot, every place and boss unlocked, lots of gold and potions.
 */
export function makeDeveloper(p: Profile): void {
  const cls = getClass(p.classId);
  p.dev = true;
  p.level = LEVEL_CAP;
  p.xp = 0;
  p.gold = 99999;
  p.maxFloor = PLACES.length - 1;
  p.bossesBeaten = AREAS.map((a) => a.boss.id);
  p.streak = 3;
  p.potions = { hp4: 20, mp4: 20, hp3: 10, mp3: 10 };
  p.spells = undefined;
  const mythic = (base: BaseType) => makeItem(LEVEL_CAP, { rarity: 'mythic', cls, base, lootName: "Gnarlroot's" });
  const weapon = cls.startWeapon;
  p.equipped = {
    head: mythic('head'),
    neck: mythic('neck'),
    chest: mythic('chest'),
    hands: mythic('hands'),
    legs: mythic('legs'),
    feet: mythic('feet'),
    ring1: mythic('ring'),
    ring2: mythic('ring'),
    mainhand: mythic(weapon),
  };
  if (!isTwoHanded(weapon) && cls.offhands.length) p.equipped.offhand = mythic(cls.offhands[0]);
  const s = derive(p);
  p.hp = s.maxHp;
  p.mp = s.maxMp;
}

/**
 * Mana that comes back after winning a fight: each point of Intellect adds
 * 0.5% (compounded) of max mana, up to 25%. About 6% at 12 Intellect, 14% at
 * 30, 22% at 50 - roughly one big spell, so potions still matter.
 */
export const REGEN_PER_INT = 0.005;
export const REGEN_CAP = 0.25;
export function manaRegen(p: Profile): number {
  const s = derive(p);
  const pct = Math.min(REGEN_CAP, 1 - (1 - REGEN_PER_INT) ** s.int);
  return Math.min(s.maxMp - p.mp, Math.max(1, Math.round(s.maxMp * pct)));
}

export function derive(p: Profile): DerivedStats {
  const cls = getClass(p.classId);
  const lv = p.level - 1;
  const g = growthPerLevel(cls);
  const s = {
    str: cls.base.str + g.str * lv,
    int: cls.base.int + g.int * lv,
    agi: cls.base.agi + g.agi * lv,
    sta: cls.base.sta + g.sta * lv,
    armor: 0,
    crit: 5,
  };
  let weaponDmg: [number, number] = [1, 2];
  for (const item of Object.values(p.equipped)) {
    if (!item) continue;
    if (item.armor) s.armor += item.armor;
    for (const [k, v] of Object.entries(item.stats) as [StatKey, number][]) s[k] += v;
    if (item.dmg) weaponDmg = item.dmg;
  }
  // Dexterity raises crit chance: +1% per 4 Dexterity.
  s.crit += Math.floor(s.agi / 4);
  // Set bonuses (3, 4 and 5 pieces of the same set).
  const set = activeSetBonus(p.equipped);
  s.crit += set.crit;
  s.armor = Math.round(s.armor * (1 + set.armorPct / 100));
  const primary = s[cls.primary];
  return {
    ...s,
    maxHp: Math.round((30 + s.sta * 5 + p.level * 6) * (1 + set.hpPct / 100)),
    maxMp: Math.round((14 + p.level * 2 + (cls.primary === 'int' ? s.int * 0.8 : s.int * 0.4 + 6)) * (1 + set.mpPct / 100)),
    // One-handed weapons hit harder per swing so sword-and-shield heroes keep up
    // with two-handed staves and bows (the off-hand adds defense, not damage).
    power: (((weaponDmg[0] + weaponDmg[1]) / 2) * (p.equipped.mainhand && !isTwoHanded(p.equipped.mainhand.base) ? 1.5 : 1) + primary * 0.9 + p.level) * (1 + set.powerPct / 100),
    weaponDmg,
  };
}

/** Adds XP, returns how many levels were gained. */
export function gainXp(p: Profile, xp: number): number {
  if (p.level >= LEVEL_CAP) return 0;
  p.xp += xp;
  let gained = 0;
  while (p.level < LEVEL_CAP && p.xp >= xpToNext(p.level)) {
    p.xp -= xpToNext(p.level);
    p.level++;
    gained++;
  }
  if (p.level >= LEVEL_CAP) p.xp = 0;
  if (gained) {
    const s = derive(p);
    p.hp = s.maxHp;
    p.mp = s.maxMp;
  }
  return gained;
}

export function clampVitals(p: Profile): void {
  const s = derive(p);
  p.hp = Math.min(p.hp, s.maxHp);
  p.mp = Math.min(p.mp, s.maxMp);
}

/**
 * Equip an item from the bag. Handles rings (fills an empty ring slot first)
 * and two-handed weapons (which also remove the off-hand, and vice versa).
 * Returns false if the bag is too full to hold what comes off.
 */
export function equip(p: Profile, item: Item, slotHint?: Slot): boolean {
  const options = slotsFor(item.base);
  let slot = slotHint && options.includes(slotHint) ? slotHint : options.find((s) => !p.equipped[s]) ?? options[0];

  const removing: Item[] = [];
  if (p.equipped[slot]) removing.push(p.equipped[slot]!);
  if (slot === 'mainhand' && isTwoHanded(item.base) && p.equipped.offhand) removing.push(p.equipped.offhand);
  if (slot === 'offhand' && p.equipped.mainhand && isTwoHanded(p.equipped.mainhand.base)) removing.push(p.equipped.mainhand);

  const bagAfter = p.bag.length - 1 + removing.length;
  if (bagAfter > BAG_SIZE) return false;

  p.bag = p.bag.filter((b) => b.id !== item.id);
  for (const r of removing) {
    for (const s of Object.keys(p.equipped) as Slot[]) if (p.equipped[s]?.id === r.id) delete p.equipped[s];
    p.bag.push(r);
  }
  p.equipped[slot] = item;
  clampVitals(p);
  return true;
}

export function unequip(p: Profile, slot: Slot): boolean {
  const item = p.equipped[slot];
  if (!item || p.bag.length >= BAG_SIZE) return false;
  delete p.equipped[slot];
  p.bag.push(item);
  clampVitals(p);
  return true;
}

export function classOf(p: Profile): ClassDef {
  return getClass(p.classId);
}

// ---------- Saving ----------
// Saves live on the device for now. Cloud save (Google / email login) will
// plug in here later without changing the rest of the game.

const KEY = 'learning-dungeon.profiles.v1';

export function loadProfiles(): Profile[] {
  try {
    const raw = localStorage.getItem(KEY);
    const list = raw ? (JSON.parse(raw) as Profile[]) : [];
    // Older saves are missing newer settings (grade, topics).
    for (const p of list) {
      p.settings = upgradeSettings(p.settings ?? {});
      p.potions = upgradePotions(p.potions);
      p.bossesBeaten ??= p.bossKills > 0 ? ['grukk'] : [];
    }
    return list;
  } catch {
    return [];
  }
}

export function saveProfile(p: Profile): void {
  p.lastPlayed = Date.now();
  const all = loadProfiles().filter((x) => x.id !== p.id);
  all.push(p);
  try {
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch {
    // Storage full or blocked; the game keeps running from memory.
  }
}

export function deleteProfile(id: string): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(loadProfiles().filter((x) => x.id !== id)));
  } catch {
    /* ignore */
  }
}

/** The profile currently being played, shared by all scenes. */
export const session: { profile: Profile | null } = { profile: null };

export function current(): Profile {
  if (!session.profile) throw new Error('No profile loaded');
  return session.profile;
}
