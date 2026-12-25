import { setCountry, setLang } from '../i18n';
import { defaultLearningSettings, isCorrect, newLearningStats, QuestionEngine } from './engine';
import { GRADES_FR, type Grade } from './curriculum';
import type { Question } from './types';

const num = (answer: string): Question => ({ id: 'x', subject: 'math', topic: 'e-add', difficulty: 1, prompt: '15 + 5 = ?', input: 'number', answer, explanation: '' });

describe('answers and repeats', () => {
  afterAll(() => {
    setLang('en');
    setCountry('us');
  });

  it('a typed number is right even with a zero in front (the box shows 20 for "020")', () => {
    expect(isCorrect(num('20'), '20')).toBe(true);
    expect(isCorrect(num('20'), '020')).toBe(true);
    expect(isCorrect(num('0'), '0')).toBe(true);
    expect(isCorrect(num('0'), '00')).toBe(true);
    expect(isCorrect(num('20'), '2')).toBe(false);
    expect(isCorrect(num('20'), '200')).toBe(false);
  });

  it('every typed answer the game makes is accepted, in every language, country and grade', () => {
    for (const country of ['us', 'ca'] as const) for (const lang of ['fr', 'en'] as const) {
      setCountry(country);
      setLang(lang);
      for (const grade of GRADES_FR) {
        const e = new QuestionEngine(newLearningStats(), { ...defaultLearningSettings(lang), grade: Math.min(grade, lang === 'en' ? 5 : 6) as Grade });
        for (let i = 0; i < 300; i++) {
          const q = e.next();
          if (q.input === 'number') expect(isCorrect(q, String(Number(q.answer))), `${q.prompt} = ${q.answer}`).toBe(true);
          if (q.input === 'choice') expect(q.choices, q.prompt).toContain(q.answer);
          e.record(q, i % 4 !== 0);
        }
      }
    }
  });

  it('no question comes back within 60 questions (missed ones come back once)', () => {
    for (const [lang, country] of [['fr', 'ca'], ['en', 'ca'], ['en', 'us']] as const) {
      for (const grade of [1, 2, 3] as Grade[]) {
        setCountry(country);
        setLang(lang);
        const e = new QuestionEngine(newLearningStats(), { ...defaultLearningSettings(lang), grade });
        const ids: string[] = [];
        const retried = new Map<string, number>();
        let close = 0;
        for (let i = 0; i < 200; i++) {
          const q = e.next();
          if (q.isRetry) retried.set(q.id, (retried.get(q.id) ?? 0) + 1);
          else {
            const last = ids.lastIndexOf(q.id);
            if (last >= 0 && ids.length - last < 60) close++;
            ids.push(q.id);
          }
          // Wrong every time it comes back, to check it isn't asked over and over.
          e.record(q, !q.isRetry && i % 3 !== 0);
        }
        expect(close, `${lang} ${country} grade ${grade}`).toBeLessThanOrEqual(2);
        expect(Math.max(0, ...retried.values())).toBeLessThanOrEqual(2);
      }
    }
  });
});

describe('shape questions show their shape', () => {
  it('every "how many sides / corners" question has a picture to trace', async () => {
    const { makeMathQuestion } = await import('./math');
    for (const lang of ['en', 'fr'] as const) {
      setLang(lang);
      for (const d of [1, 2, 3] as const) {
        for (let i = 0; i < 300; i++) {
          const q = makeMathQuestion('e-shapes', d);
          if (/sides|côtés|corners|sommets/.test(q.prompt) && q.input === 'number' && !/cube/.test(q.prompt)) expect(q.shape, q.prompt).toBeTruthy();
        }
      }
    }
    setLang('en');
  });
});
