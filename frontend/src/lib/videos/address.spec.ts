import { describe, expect, it } from 'vitest';
import { ALL_VIDEOS, type Uploader } from '#lib/videos/list.ts';
import { listFrom, listParams } from './address.ts';

const JAWED: Uploader = {
	source: 'YOUTUBE',
	uploader_id: 'UC4QobU6STFB0P71PMvOGN5A',
	name: null
};

describe('listFrom', () => {
	it('reads the order, the kind, the uploader and the tags', () => {
		const link = new URLSearchParams(
			'sort=oldest&kind=video&source=YOUTUBE&uploader_id=UC4QobU6STFB0P71PMvOGN5A&tag=pasta&tag=cooking'
		);

		expect(listFrom(link)).toEqual({
			sort: 'oldest',
			kind: 'video',
			uploader: JAWED,
			tags: ['cooking', 'pasta'],
			untagged: false
		});
	});

	it('is every video, newest first, when the address names nothing', () => {
		expect(listFrom(new URLSearchParams())).toEqual(ALL_VIDEOS);
	});

	it('leaves out an uploader on a site it does not know', () => {
		const link = new URLSearchParams('source=VIMEO&uploader_id=123');

		expect(listFrom(link).uploader).toBeNull();
	});

	it('leaves out an uploader without their id', () => {
		expect(listFrom(new URLSearchParams('source=YOUTUBE')).uploader).toBeNull();
	});

	it('reads each tag as the server keeps it, once, leaving out a word that is no tag', () => {
		const link = new URLSearchParams('tag=%23Cooking&tag=c%2B%2B&tag=cooking');

		expect(listFrom(link).tags).toEqual(['cooking']);
	});

	it('reads Videos, and Shorts for anything else', () => {
		expect(listFrom(new URLSearchParams('kind=video')).kind).toBe('video');
		expect(listFrom(new URLSearchParams('kind=reel')).kind).toBe('short');
		expect(listFrom(new URLSearchParams('')).kind).toBe('short');
	});

	it('reads the untagged videos, but not together with tags', () => {
		expect(listFrom(new URLSearchParams('untagged=true')).untagged).toBe(true);
		expect(listFrom(new URLSearchParams('untagged=true&tag=cooking')).untagged).toBe(false);
	});
});

describe('listParams', () => {
	it('leaves out the defaults', () => {
		expect(listParams(ALL_VIDEOS).toString()).toBe('');
	});

	it('is read back as the same list', () => {
		const params = listParams({
			sort: 'oldest',
			kind: 'video',
			uploader: { ...JAWED, name: 'jawed' },
			tags: ['cooking', 'pasta'],
			untagged: false
		});

		expect(listFrom(params)).toEqual({
			sort: 'oldest',
			kind: 'video',
			uploader: JAWED,
			tags: ['cooking', 'pasta'],
			untagged: false
		});
	});

	it('writes the untagged videos', () => {
		expect(listParams({ ...ALL_VIDEOS, untagged: true }).toString()).toBe('untagged=true');
	});
});
