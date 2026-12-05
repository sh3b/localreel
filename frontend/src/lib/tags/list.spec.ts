import { describe, expect, it } from 'vitest';
import type { TagCounts } from '#lib/api/client.ts';
import { ALL_VIDEOS, type VideoList } from '#lib/videos/list.ts';
import { TagList } from './list.svelte.ts';

function counts(...names: string[]): TagCounts {
	return { tags: names.map((name) => ({ name, count: 1 })), videos: 1, untagged: 0 };
}

describe('TagList', () => {
	it('loads your tags', async () => {
		const list = new TagList({ counts: () => Promise.resolve(counts('cooking')) });

		await list.load(null);

		expect(list.tags.map((tag) => tag.name)).toEqual(['cooking']);
		expect(list.loadFailed).toBe(false);
	});

	it('keeps the tags it had when a load fails', async () => {
		let fail = false;
		const list = new TagList({
			counts: () => (fail ? Promise.reject(new Error('down')) : Promise.resolve(counts('cooking')))
		});
		await list.load(null);
		fail = true;

		await list.load(null);

		expect(list.tags.map((tag) => tag.name)).toEqual(['cooking']);
		expect(list.loadFailed).toBe(true);
	});

	it('drops an answer that comes after a newer one', async () => {
		const answers: Array<(value: TagCounts) => void> = [];
		const list = new TagList({
			counts: () => new Promise((resolve) => answers.push(resolve))
		});

		const older = list.load(null);
		const newer = list.load(null);
		answers[1](counts('pasta'));
		answers[0](counts('cooking'));
		await Promise.all([older, newer]);

		expect(list.tags.map((tag) => tag.name)).toEqual(['pasta']);
	});

	it('counts within the list given', async () => {
		const asked: Array<VideoList | null> = [];
		const list = new TagList({
			counts: (filter) => {
				asked.push(filter);
				return Promise.resolve({ tags: [], videos: 3, untagged: 1 });
			}
		});
		const cooking = { ...ALL_VIDEOS, tags: ['cooking'] };

		await list.load(cooking);

		expect(asked).toEqual([cooking]);
		expect([list.videos, list.untagged]).toEqual([3, 1]);
	});
});
