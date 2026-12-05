import { describe, expect, it } from 'vitest';
import type { Uploader } from '#lib/videos/stream.svelte.ts';
import { listFrom, listParams } from './address.ts';

const JAWED: Uploader = {
	source: 'YOUTUBE',
	uploader_id: 'UC4QobU6STFB0P71PMvOGN5A',
	name: null
};

describe('listFrom', () => {
	it('reads the order and the uploader', () => {
		const link = new URLSearchParams(
			'sort=oldest&source=YOUTUBE&uploader_id=UC4QobU6STFB0P71PMvOGN5A'
		);

		expect(listFrom(link)).toEqual({ sort: 'oldest', uploader: JAWED });
	});

	it('is everyone, newest first, when the address names neither', () => {
		expect(listFrom(new URLSearchParams())).toEqual({ sort: 'newest', uploader: null });
	});

	it('leaves out an uploader on a site it does not know', () => {
		const link = new URLSearchParams('source=VIMEO&uploader_id=123');

		expect(listFrom(link).uploader).toBeNull();
	});

	it('leaves out an uploader without their id', () => {
		expect(listFrom(new URLSearchParams('source=YOUTUBE')).uploader).toBeNull();
	});
});

describe('listParams', () => {
	it('leaves out the defaults', () => {
		expect(listParams({ sort: 'newest', uploader: null }).toString()).toBe('');
	});

	it('is read back as the same list', () => {
		const params = listParams({ sort: 'oldest', uploader: { ...JAWED, name: 'jawed' } });

		expect(listFrom(params)).toEqual({ sort: 'oldest', uploader: JAWED });
	});
});
