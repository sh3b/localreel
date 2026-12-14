import { describe, expect, it } from 'vitest';
import { ALL_VIDEOS, isFiltered, listQuery } from './list.ts';

const JAWED = { source: 'YOUTUBE', uploader_id: 'UC4QobU6STFB0P71PMvOGN5A', name: null } as const;

describe('isFiltered', () => {
	it('is whether a filter leaves videos out; the order and the kind do not count', () => {
		expect(isFiltered(ALL_VIDEOS)).toBe(false);
		expect(isFiltered({ ...ALL_VIDEOS, sort: 'oldest' })).toBe(false);
		expect(isFiltered({ ...ALL_VIDEOS, kind: 'video' })).toBe(false);
		expect(isFiltered({ ...ALL_VIDEOS, uploader: JAWED })).toBe(true);
		expect(isFiltered({ ...ALL_VIDEOS, tags: ['cooking'] })).toBe(true);
		expect(isFiltered({ ...ALL_VIDEOS, untagged: true })).toBe(true);
	});
});

describe('listQuery', () => {
	it('is the filters as the API takes them', () => {
		const list = { ...ALL_VIDEOS, uploader: JAWED, tags: ['cooking', 'pasta'] };

		expect(listQuery(list)).toEqual({
			kind: 'short',
			source: 'YOUTUBE',
			uploader_id: 'UC4QobU6STFB0P71PMvOGN5A',
			tag: ['cooking', 'pasta'],
			untagged: false
		});
	});

	it('sends the kind, and leaves out the filters not set', () => {
		expect(listQuery(ALL_VIDEOS)).toEqual({
			kind: 'short',
			source: null,
			uploader_id: null,
			tag: null,
			untagged: false
		});
	});
});
