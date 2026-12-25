// Canadian spelling for the English questions when Canada is picked:
// colour, favourite, neighbour, centre, metre, litre... (US: color, favorite).
import type { Question } from './types';

const BASE: Record<string, string> = {
  color: 'colour', colorful: 'colourful', colorless: 'colourless', colored: 'coloured', recolor: 'recolour',
  favorite: 'favourite', favor: 'favour', neighbor: 'neighbour', neighborhood: 'neighbourhood',
  honor: 'honour', flavor: 'flavour', behavior: 'behaviour', harbor: 'harbour', humor: 'humour', labor: 'labour', rumor: 'rumour',
  center: 'centre', theater: 'theatre', gray: 'grey',
  meter: 'metre', centimeter: 'centimetre', millimeter: 'millimetre', kilometer: 'kilometre', liter: 'litre', milliliter: 'millilitre',
  // The one reading passage about a US state.
  massachusetts: 'Canada',
};
const WORDS = new Map<string, string>();
for (const [us, ca] of Object.entries(BASE)) {
  WORDS.set(us, ca);
  if (us !== 'massachusetts') WORDS.set(`${us}s`, `${ca}s`);
}
const RE = new RegExp(`\\b(${[...WORDS.keys()].join('|')})\\b`, 'gi');

/** Keep the case: color -> colour, Color -> Colour, COLOR -> COLOUR. */
function swap(word: string): string {
  const ca = WORDS.get(word.toLowerCase())!;
  if (word === word.toUpperCase() && word.length > 1) return ca.toUpperCase();
  if (word[0] === word[0].toUpperCase()) return ca[0].toUpperCase() + ca.slice(1);
  return ca;
}

export function canadianSpelling(s: string): string {
  return s.replace(RE, swap);
}

/** The same question with Canadian spelling everywhere it is shown or checked. */
export function canadianQuestion(q: Question): Question {
  const f = canadianSpelling;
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
