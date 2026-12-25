import { localQuestion, localSpelling } from './localSpelling';

const canadianSpelling = (s: string) => localSpelling(s, 'ca');
const canadianQuestion = (q: Parameters<typeof localQuestion>[0]) => localQuestion(q, 'ca');
import { defaultLearningSettings, newLearningStats, QuestionEngine } from './engine';
import { setCountry, setLang } from '../i18n';

describe('local spelling and money', () => {
  it('the UK uses mum, pounds and pence; Australia uses mum and dollars', () => {
    expect(localSpelling('Mom gives you $1. You spend 25¢. How many cents are left?', 'uk')).toBe('Mum gives you £1. You spend 25p. How many pence are left?');
    expect(localSpelling('Mom has 3 dollars and my favorite color.', 'au')).toBe('Mum has 3 dollars and my favourite colour.');
    expect(localSpelling('My favorite color', 'us')).toBe('My favorite color');
  });
});

describe('Canadian spelling', () => {
  afterAll(() => setCountry('us'));

  it('swaps US spellings and keeps the case', () => {
    expect(canadianSpelling('My favorite color is gray.')).toBe('My favourite colour is grey.');
    expect(canadianSpelling('Which word is the opposite of COLOR?')).toBe('Which word is the opposite of COLOUR?');
    expect(canadianSpelling('3 meters and 20 centimeters')).toBe('3 metres and 20 centimetres');
    // Only whole words.
    expect(canadianSpelling('a thermometer and a diameter')).toBe('a thermometer and a diameter');
  });

  it('a spelling question stays right: the answer and the choices change together', () => {
    const q = canadianQuestion({ id: 'x', subject: 'reading', topic: 'spelling', difficulty: 2, prompt: 'Which is spelled right?', input: 'choice', answer: 'favorite', choices: ['favrite', 'favorite', 'faverite'], explanation: "Favorite has 'favor' inside it." });
    expect(q.answer).toBe('favourite');
    expect(q.choices).toContain(q.answer);
    expect(q.explanation).toBe("Favourite has 'favour' inside it.");
  });

  it('English questions in Canada use Canadian spelling, US ones do not', () => {
    setLang('en');
    const ask = () => {
      const e = new QuestionEngine(newLearningStats(), { ...defaultLearningSettings('en'), grade: 4 });
      return Array.from({ length: 1500 }, () => {
        const q = e.next();
        e.record(q, true);
        return [q.prompt, q.answer, ...(q.choices ?? []), q.explanation].join(' ');
      }).join(' ');
    };
    setCountry('ca');
    const ca = ask();
    expect(ca).not.toMatch(/\b(color|favorite|neighbor|meters?|centimeters?)\b/i);
    setCountry('us');
    expect(ask()).not.toMatch(/\b(colour|favourite|neighbour|metres?|centimetres?)\b/i);
  });
});
