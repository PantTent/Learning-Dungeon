import { activeSetBonus, makeSetItem, pickSet, SET_DROP, SETS, setCounts } from './sets';
import { CLASSES } from './classes';
import { isOffhand, isWeapon, makeItem } from './items';
import { getClass } from './classes';
import { derive, newProfile } from '../state/profile';
import type { Item } from './items';

describe('item sets', () => {
  it('every set has 5 pieces and 3 bonus steps', () => {
    for (const s of SETS) {
      expect(new Set(s.pieces).size).toBe(5);
      expect(s.bonuses.length).toBe(3);
    }
  });

  it('bonuses switch on at 3, 4 and 5 pieces and add up', () => {
    const set = SETS.find((s) => s.id === 'wild')!;
    const worn = (n: number) => Object.fromEntries(set.pieces.slice(0, n).map((b) => [b, { set: 'wild' } as Item]));
    expect(activeSetBonus(worn(2)).hpPct).toBe(0);
    expect(activeSetBonus(worn(3)).hpPct).toBe(10);
    expect(activeSetBonus(worn(4))).toMatchObject({ hpPct: 10, armorPct: 10 });
    expect(activeSetBonus(worn(5))).toMatchObject({ hpPct: 25, armorPct: 10 });
    expect(setCounts(worn(4)).get('wild')).toBe(4);
  });

  it('wearing a full set makes the hero stronger', () => {
    const p = newProfile('Sam', 'warrior');
    p.level = 10;
    const before = derive(p).maxHp;
    const set = SETS.find((s) => s.id === 'wild')!;
    for (const base of set.pieces) {
      const it = makeSetItem(10, getClass('warrior'), set);
      it.base = base;
      it.stats = {};
      it.armor = 0;
      p.equipped[base] = it;
    }
    expect(derive(p).maxHp).toBe(Math.round(before * 1.25));
  });

  it('set pieces are named after their set', () => {
    const it = makeSetItem(12, getClass('mage'), SETS[0]);
    expect(it.set).toBe(SETS[0].id);
    expect(it.name.startsWith(SETS[0].name)).toBe(true);
  });
});

describe('loot fits the class', () => {
  for (const cls of CLASSES) {
    it(`${cls.name} only finds stats and weapons it can use`, () => {
      const ok = new Set([cls.primary, 'sta', 'crit', 'armor']);
      for (let i = 0; i < 1500; i++) {
        const it = i % 5 === 0 ? makeSetItem(1 + (i % 30), cls) : makeItem(1 + (i % 30), { cls, boss: i % 7 === 0 });
        for (const k of Object.keys(it.stats)) expect(ok.has(k as never), `${it.name}: ${k}`).toBe(true);
        if (isWeapon(it.base)) expect(cls.weapons).toContain(it.base);
        if (isOffhand(it.base)) expect(cls.offhands).toContain(it.base);
        expect(Object.keys(it.stats).length).toBeGreaterThan(0);
      }
    });
  }

  it('set pieces drop from bosses, Elite and Legendary monsters', () => {
    expect(SET_DROP.boss).toBeGreaterThan(0);
    expect(SET_DROP.elite).toBeGreaterThan(0);
    expect(SET_DROP.legendary).toBeGreaterThan(SET_DROP.elite);
  });

  it('new set pieces usually join the set the hero is collecting', () => {
    const wild = SETS.find((s) => s.id === 'wild')!;
    const owned = [makeSetItem(10, undefined, wild), makeSetItem(10, undefined, wild)];
    const hits = Array.from({ length: 1000 }, () => pickSet(owned).id === 'wild').filter(Boolean).length;
    expect(hits).toBeGreaterThan(550);
    expect(SETS).toContain(pickSet([]));
  });
});
