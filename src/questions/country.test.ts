import { defaultLearningSettings, newLearningStats, QuestionEngine } from './engine';
import { gradeLabel, groupsForGrade, mathTopicsForGrade, topicGroups, type Grade } from './curriculum';
import { ladderFor } from './ladders';
import { EARLY_GENERATORS } from './mathEarly';
import { makeMathQuestion, mathTopicLevels } from './math';
import { countryName, getUnits, setCountry, setLang, tr } from '../i18n';

describe('Canadian school program', () => {
  beforeEach(() => setCountry('ca'));
  afterAll(() => {
    setCountry('us');
    setLang('en');
  });

  it('has a ladder of real topics for every math group, easiest first, in both languages', () => {
    for (const lang of ['en', 'fr'] as const) {
      setLang(lang);
      for (const g of topicGroups(lang).filter((x) => x.subject === 'math')) {
        const steps = ladderFor(g.id, lang);
        expect(steps.length, `${lang} ${g.id}`).toBeGreaterThan(0);
        for (let i = 1; i < steps.length; i++) expect(steps[i].g).toBeGreaterThanOrEqual(steps[i - 1].g);
        for (const st of steps) {
          for (const t of st.topics) {
            expect(g.topics, `${g.id} owns ${t}`).toContain(t);
            expect(mathTopicLevels(t).length || EARLY_GENERATORS[t]?.levels.length, t).toBeTruthy();
          }
        }
      }
    }
  });

  it('keeps later topics out of the early grades', () => {
    setLang('en');
    const upTo = (g: Grade) => new Set(ladderFor('fractions', 'en').filter((s) => s.g <= g).flatMap((s) => s.topics));
    expect(upTo(2).size).toBe(0); // fractions start in grade 3
    const all = (['multiply', 'divide', 'add-sub', 'numbers', 'fractions', 'decimals', 'measure', 'word'] as const).flatMap((id) =>
      ladderFor(id, 'en').flatMap((s) => s.topics),
    );
    // Adding fractions, angles and order of operations come after grade 5 in Nova Scotia.
    for (const t of ['fractions-add', 'fractions-unlike', 'fractions-mult', 'angles', 'order-ops', 'mult-3x2']) expect(all).not.toContain(t);
    expect(mathTopicsForGrade(2, 'en')).not.toContain('e-money');
    expect(mathTopicsForGrade(3, 'en')).toContain('e-money');
    setLang('fr');
    expect(groupsForGrade(1, 'fr').map((g) => g.id)).not.toContain('fr-mult');
    expect(ladderFor('fr-mesure', 'fr').filter((s) => s.g === 2).flatMap((s) => s.topics)).not.toContain('e-money');
  });

  it('grade 3 times tables and sharing stay within 5 x 5', () => {
    for (const lang of ['en', 'fr'] as const) {
      setLang(lang);
      for (let i = 0; i < 300; i++) {
        for (const topic of ['e-mult', 'e-div']) {
          const q = makeMathQuestion(topic, 3);
          const nums = (q.prompt.match(/\d+/g) ?? []).map(Number);
          if (topic === 'e-mult') expect(Number(q.answer), q.prompt).toBeLessThanOrEqual(25);
          else expect(Math.max(...nums), q.prompt).toBeLessThanOrEqual(25);
        }
      }
    }
  });

  it('serves only grade-appropriate math for a grade 3 child in French', () => {
    setLang('fr');
    const settings = { ...defaultLearningSettings('fr'), grade: 3 as Grade, mathPercent: 100 };
    const e = new QuestionEngine(newLearningStats(), settings);
    // Grade 3, or one grade up when the child does very well.
    const ok = new Set([...mathTopicsForGrade(3, 'fr'), ...mathTopicsForGrade(4, 'fr')]);
    for (let i = 0; i < 200; i++) {
      const q = e.next();
      if (q.subject === 'math') expect(ok.has(q.topic) || q.topic.startsWith('e-'), q.topic).toBe(true);
      e.record(q, true);
    }
  });

  it('follows the Canadian program for 1re to 3e annee, the same as in English', () => {
    setLang('fr');
    // Money starts in 3e (like grade 3 in English), no cm or m before 3e.
    for (const g of [1, 2] as Grade[]) expect(mathTopicsForGrade(g, 'fr')).not.toContain('e-money');
    expect(mathTopicsForGrade(3, 'fr')).toContain('e-money');
    expect(mathTopicsForGrade(2, 'fr')).not.toContain('e-measure');
    expect(ladderFor('fr-mesure', 'fr').filter((s) => s.g < 3).flatMap((s) => s.topics)).not.toContain('e-money');
    for (let i = 0; i < 300; i++) {
      // 1re: comparing numbers up to 20.
      const c = makeMathQuestion('e-compare', 1);
      for (const n of (c.prompt.match(/\d+/g) ?? []).map(Number)) expect(n, c.prompt).toBeLessThanOrEqual(20);
      // 2e: days in a week and months in a year only.
      const t = makeMathQuestion('e-time', 2);
      expect(['7', '12'], t.prompt).toContain(t.answer);
      // 3e: perimeters add up every side.
      const m = makeMathQuestion('e-measure', 3);
      if (m.prompt.includes('périmètre')) {
        const sides = (m.prompt.match(/\d+/g) ?? []).map(Number);
        const total = sides.length === 2 ? 2 * (sides[0] + sides[1]) : sides.reduce((a, b) => a + b, 0);
        expect(Number(m.answer), m.prompt).toBe(total);
      }
      if (m.prompt.includes('grammes')) expect(Number(m.answer) % 1000).toBe(0);
    }
  });

  it('uses metric units and the right names', () => {
    setLang('en');
    expect(getUnits()).toBe('metric');
    expect(countryName('ca')).toBe('Canada');
    expect(countryName('us')).toBe('United States');
    setLang('fr');
    expect(countryName('us')).toBe('États-Unis');
    setLang('en');
  });
});

describe('United Kingdom and Australia', () => {
  afterAll(() => {
    setCountry('us');
    setLang('en');
  });

  it('use metric, say "Year" and number the years their own way', () => {
    setLang('en');
    setCountry('uk');
    expect(getUnits()).toBe('metric');
    expect(tr('Grade {g} level', { g: gradeLabel(4) })).toBe('Year 5 level');
    setCountry('au');
    expect(getUnits()).toBe('metric');
    expect(tr('Grade {g} level', { g: gradeLabel(4) })).toBe('Year 4 level');
    expect(tr('Questions follow what kids learn in each grade in Australia.')).toBe('Questions follow what kids learn in each year in Australia.');
    setCountry('us');
    expect(tr('Grade {g} level', { g: gradeLabel(4) })).toBe('Grade 4 level');
  });

  it('the UK follows the US program, Australia the Canadian one without its coins', () => {
    setLang('en');
    setCountry('us');
    const us = mathTopicsForGrade(4, 'en');
    setCountry('uk');
    expect(mathTopicsForGrade(4, 'en')).toEqual(us);
    setCountry('au');
    for (const g of [1, 2, 3, 4, 5] as Grade[]) expect(mathTopicsForGrade(g, 'en')).not.toContain('e-money');
    for (const id of ['multiply', 'measure', 'word', 'add-sub']) expect(ladderFor(id, 'en').flatMap((s) => s.topics)).not.toContain('e-money');
  });

  it('their questions use British spelling, and UK money is in pounds', () => {
    setLang('en');
    for (const c of ['uk', 'au'] as const) {
      setCountry(c);
      for (const grade of [2, 3, 4] as Grade[]) {
        const e = new QuestionEngine(newLearningStats(), { ...defaultLearningSettings('en'), grade });
        for (let i = 0; i < 400; i++) {
          const q = e.next();
          const all = [q.prompt, q.answer, ...(q.choices ?? []), q.explanation].join(' ');
          expect(all, all).not.toMatch(/\b(color|favorite|meters?|centimeters?|Mom)\b/);
          if (c === 'uk') expect(all, all).not.toMatch(/\$\d|\d¢|toonie|quarters? \(25/);
          if (q.input === 'number') expect(q.answer).toMatch(/^\d+$/);
          if (q.input === 'choice') expect(q.choices).toContain(q.answer);
          e.record(q, i % 3 !== 0);
        }
      }
    }
  });
});
