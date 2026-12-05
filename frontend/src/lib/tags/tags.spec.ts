import { describe, expect, it } from 'vitest';
import { countTags, looksAlike, suggestFilter, suggestTags, tagOf } from './tags.ts';

describe('tagOf', () => {
	it('is the tag the server would keep', () => {
		expect(tagOf(' #Cooking ')).toBe('cooking');
		expect(tagOf('15-minute_lunch')).toBe('15-minute_lunch');
		expect(tagOf('Café')).toBe('café');
		expect(tagOf('قرآن')).toBe('قرآن');
		expect(tagOf('قُرْآن')).toBe('قُرْآن');
		expect(tagOf('हिंदी')).toBe('हिंदी');
	});

	it('is nothing for what cannot be a tag', () => {
		for (const text of ['', '#', 'c++', 'kwo.owk', 'two words', 'a'.repeat(41)]) {
			expect(tagOf(text)).toBeNull();
		}
	});
});

describe('looksAlike', () => {
	it('matches the same first five letters', () => {
		expect(looksAlike('recipes', 'recipe')).toBe(true);
		expect(looksAlike('programmer', 'programming')).toBe(true);
		expect(looksAlike('dating', 'dates')).toBe(false);
	});

	it('matches a shorter word by its whole length', () => {
		expect(looksAlike('tours', 'tour')).toBe(true);
		expect(looksAlike('pa', 'pasta')).toBe(true);
		expect(looksAlike('', 'pasta')).toBe(true);
	});
});

describe('suggestTags', () => {
	it('offers your tags first, then the site tags, each once', () => {
		const suggestions = suggestTags('pa', ['pastry', 'cooking', 'pasta'], ['pasta', 'pan'], []);

		expect(suggestions).toEqual([
			{ tag: 'pastry', note: null, fillsBox: false },
			{ tag: 'pasta', note: null, fillsBox: false },
			{ tag: 'pan', note: 'source', fillsBox: true }
		]);
	});

	it('puts the tag typed exactly first', () => {
		const tags = suggestTags('#Pasta', ['pasta-sauce', 'pasta'], [], []).map((s) => s.tag);

		expect(tags).toEqual(['pasta', 'pasta-sauce']);
	});

	it('keeps your look-alike tag before the site tag typed exactly', () => {
		const tags = suggestTags('recipes', ['recipe'], ['recipes'], []).map((s) => s.tag);

		expect(tags).toEqual(['recipe', 'recipes']);
	});

	it('leaves out the tags already taken', () => {
		const tags = suggestTags('', ['cooking', 'pasta'], ['pasta', 'italian'], ['pasta']);

		expect(tags.map((s) => s.tag)).toEqual(['cooking', 'italian']);
	});

	it('offers every one, the site tags after all of yours', () => {
		const yours = Array.from({ length: 12 }, (_, i) => `tag${i}`);

		const tags = suggestTags('', yours, ['site'], []).map((s) => s.tag);

		expect(tags).toHaveLength(13);
		expect(tags.at(-1)).toBe('site');
	});
});

describe('suggestFilter', () => {
	it('offers the tags that look like what was typed, with their counts, none picked', () => {
		const counts = [
			{ name: 'pasta', count: 8 },
			{ name: 'cooking', count: 5 },
			{ name: 'pastry', count: 2 }
		];

		expect(suggestFilter('pa', counts, ['pastry'])).toEqual([
			{ tag: 'pasta', note: '8', fillsBox: false }
		]);
	});
});

describe('countTags', () => {
	it('counts the videos carrying each tag, most carried first', () => {
		const videos = [{ tags: ['pasta', 'cooking'] }, { tags: ['cooking'] }, { tags: [] }];

		expect(countTags(videos)).toEqual([
			{ name: 'cooking', count: 2 },
			{ name: 'pasta', count: 1 }
		]);
	});
});
