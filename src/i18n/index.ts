// Language support. Every piece of on-screen English goes through tr(), which
// looks it up in the current language's dictionary (keyed by the English
// text) and fills in {placeholders}. Missing translations fall back to
// English, and a test checks that every translated literal has a French entry.
import { FR_BATTLE } from './fr/battle';
import { FR_DATA } from './fr/data';
import { FR_DUNGEON } from './fr/dungeon';
import { FR_HUB } from './fr/hub';
import { FR_FARM } from './fr/farm';
import { FR_SPACE } from './fr/space';
import { FR_ANIMALS } from './fr/animals';
import { FR_MENUS } from './fr/menus';

export type Lang = 'en' | 'fr';

export const LANGS: { id: Lang; label: string; speech: string }[] = [
  { id: 'en', label: 'English', speech: 'en-US' },
  { id: 'fr', label: 'Français', speech: 'fr-CA' },
];

export const FR: Record<string, string> = { ...FR_DATA, ...FR_MENUS, ...FR_DUNGEON, ...FR_BATTLE, ...FR_HUB, ...FR_FARM, ...FR_SPACE, ...FR_ANIMALS };

const KEY = 'learning-dungeon.lang';
let lang: Lang = 'en';
try {
  const saved = globalThis.localStorage?.getItem(KEY);
  if (saved === 'en' || saved === 'fr') lang = saved;
} catch {
  /* storage blocked */
}

export function getLang(): Lang {
  return lang;
}

export function setLang(l: Lang): void {
  lang = l;
  try {
    globalThis.localStorage?.setItem(KEY, l);
  } catch {
    /* storage blocked */
  }
}

/**
 * Where the child lives. The country picks the measuring units, the spelling,
 * what school years are called and the school program:
 * - United States: inches, miles and pounds; the Massachusetts frameworks
 *   (Common Core, among the strongest in the US).
 * - Canada: metric; the common program most provinces share (the Western and
 *   Atlantic framework), in English or French.
 * - United Kingdom: metric, British spelling, "Year 5" = US grade 4; England's
 *   National Curriculum is about as demanding as the Common Core, so it uses
 *   the US program.
 * - Australia: metric, British spelling, "Year 4" = US grade 4; the Australian
 *   Curriculum moves at about the Canadian pace, so it uses that program.
 */
export type Country = 'us' | 'ca' | 'uk' | 'au';

export const COUNTRIES: { id: Country; name: string; langs: Lang[] }[] = [
  { id: 'us', name: 'United States', langs: ['en'] },
  { id: 'ca', name: 'Canada', langs: ['en', 'fr'] },
  { id: 'uk', name: 'United Kingdom', langs: ['en'] },
  { id: 'au', name: 'Australia', langs: ['en'] },
];

/** Which grade-by-grade program the questions follow. */
export function schoolProgram(): 'us' | 'ca' {
  const c = getCountry();
  return c === 'ca' || c === 'au' ? 'ca' : 'us';
}

/** School years are "Years" in the UK and Australia; UK Year 5 is US grade 4. */
export function usesYears(): boolean {
  const c = getCountry();
  return c === 'uk' || c === 'au';
}

const COUNTRY_KEY = 'learning-dungeon.country';
let country: Country = 'us';
try {
  const saved = globalThis.localStorage?.getItem(COUNTRY_KEY);
  if (saved === 'us' || saved === 'ca' || saved === 'uk' || saved === 'au') country = saved;
  // Older saves: a Nova Scotia school meant Canada.
  else if (globalThis.localStorage?.getItem('learning-dungeon.region') === 'ns') country = 'ca';
} catch {
  /* storage blocked */
}

/** French is only offered in Canada, so French always means Canada. */
export function getCountry(): Country {
  return lang === 'fr' ? 'ca' : country;
}

/** Pick a country; switches to its first language if the current one is not spoken there. */
export function setCountry(c: Country): void {
  country = c;
  if (!COUNTRIES.find((x) => x.id === c)!.langs.includes(lang)) setLang(COUNTRIES.find((x) => x.id === c)!.langs[0]);
  try {
    globalThis.localStorage?.setItem(COUNTRY_KEY, c);
  } catch {
    /* storage blocked */
  }
}

/** "United States" / "États-Unis", "Canada", "United Kingdom", "Australia". */
export function countryName(c: Country = getCountry()): string {
  return tr(COUNTRIES.find((x) => x.id === c)!.name);
}

/** Measuring units in the questions: inches, miles and pounds in the US, metric everywhere else. */
export type Units = 'imperial' | 'metric';

export function getUnits(): Units {
  return getCountry() === 'us' ? 'imperial' : 'metric';
}

export function speechLang(): string {
  if (lang === 'en' && country === 'uk') return 'en-GB';
  if (lang === 'en' && country === 'au') return 'en-AU';
  return LANGS.find((l) => l.id === lang)!.speech;
}

/** Translate an English UI string. `params` fill {name} placeholders. */
export function tr(en: string, params?: Record<string, string | number>): string {
  let s = lang === 'fr' ? (FR[en] ?? en) : en;
  if (params) s = s.replace(/\{(\w+)\}/g, (m, k: string) => (k in params ? String(params[k]) : m));
  // The UK and Australia say "Year 4", not "Grade 4".
  if (lang === 'en' && usesYears()) s = s.replace(/\b(G|g)rade(s?)\b/g, (_m, g: string, pl: string) => `${g === 'G' ? 'Y' : 'y'}ear${pl}`);
  return s;
}

/** Pick between hand-written English and French text. */
export function L(en: string, fr: string): string {
  return lang === 'fr' ? fr : en;
}

/** Whole numbers: 12,345 in English, 12 345 in French. */
export function fmtNum(n: number): string {
  const neg = n < 0;
  const digits = String(Math.abs(Math.trunc(n)));
  const sep = lang === 'fr' ? ' ' : ',';
  const out = digits.replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  return neg ? `-${out}` : out;
}

/** Decimals: 3.5 in English, 3,5 in French. */
export function fmtDec(n: number, places?: number): string {
  const s = places === undefined ? String(n) : n.toFixed(places);
  return lang === 'fr' ? s.replace('.', ',') : s;
}
