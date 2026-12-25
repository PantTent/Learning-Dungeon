// Local spelling for the English questions outside the United States:
// colour, favourite, neighbour, centre, metre, litre... in Canada, the UK and
// Australia; plus mum in the UK and Australia, and pounds and pence in the UK.
import type { Country } from '../i18n';
import type { Question } from './types';

const BRITISH: Record<string, string> = {
  color: 'colour', colorful: 'colourful', colorless: 'colourless', colored: 'coloured', recolor: 'recolour',
  favorite: 'favourite', favor: 'favour', neighbor: 'neighbour', neighborhood: 'neighbourhood',
  honor: 'honour', flavor: 'flavour', behavior: 'behaviour', harbor: 'harbour', humor: 'humour', labor: 'labour', rumor: 'rumour',
  center: 'centre', theater: 'theatre', gray: 'grey',
  meter: 'metre', centimeter: 'centimetre', millimeter: 'millimetre', kilometer: 'kilometre', liter: 'litre', milliliter: 'millilitre',
};
const EXTRA: Record<Country, Record<string, string>> = {
  us: {},
  // The one reading passage about a US state moves to the child's country.
  ca: { massachusetts: 'Canada' },
  uk: { massachusetts: 'Britain', mom: 'mum', dollar: 'pound' },
  au: { massachusetts: 'Australia', mom: 'mum' },
};
const NO_PLURAL = new Set(['massachusetts']);

const tables = new Map<Country, { words: Map<string, string>; re: RegExp }>();
function table(c: Country) {
  let t = tables.get(c);
  if (!t) {
    const words = new Map<string, string>();
    for (const [us, local] of Object.entries({ ...BRITISH, ...EXTRA[c] })) {
      words.set(us, local);
      if (!NO_PLURAL.has(us)) words.set(`${us}s`, `${local}s`);
    }
    if (c === 'uk') words.set('cents', 'pence');
    t = { words, re: new RegExp(`\\b(${[...words.keys()].join('|')})\\b`, 'gi') };
    tables.set(c, t);
  }
  return t;
}

/** Keep the case: color -> colour, Color -> Colour, COLOR -> COLOUR. */
function keepCase(word: string, local: string): string {
  if (word === word.toUpperCase() && word.length > 1) return local.toUpperCase();
  if (word[0] === word[0].toUpperCase()) return local[0].toUpperCase() + local.slice(1);
  return local;
}

export function localSpelling(s: string, c: Country): string {
  if (c === 'us') return s;
  const t = table(c);
  let out = s.replace(t.re, (w) => keepCase(w, t.words.get(w.toLowerCase())!));
  // UK money: $3 -> £3, 25¢ -> 25p.
  if (c === 'uk') out = out.replace(/\$(?=\d)/g, '£').replace(/(\d)¢/g, '$1p');
  return out;
}

/** The same question with local spelling everywhere it is shown or checked. */
export function localQuestion(q: Question, c: Country): Question {
  if (c === 'us') return q;
  const f = (s: string) => localSpelling(s, c);
  return {
    ...q,
    prompt: f(q.prompt),
    answer: f(q.answer),
    explanation: f(q.explanation),
    ...(q.choices ? { choices: q.choices.map(f) } : {}),
    ...(q.teach ? { teach: f(q.teach) } : {}),
    ...(q.say ? { say: f(q.say) } : {}),
  };
}
