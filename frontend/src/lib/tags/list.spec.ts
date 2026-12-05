import { describe, expect, it } from 'vitest';
import type { TagCounts } from '#lib/api/client.ts';
import { TagList } from './list.svelte.ts';

function counts(...names: string[]): TagCounts {
	return { tags: names.map((name) => ({ name, count: 1 })), videos: 1, untagged: 0 };
}

describe('TagList', () => {
	it('loads your tags', async () => {
		const list = new TagList({ counts: () => Promise.resolve(counts('cooking')) });

		await list.load();

		expect(list.tags.map((tag) => tag.name)).toEqual(['cooking']);
		expect(list.loadFailed).toBe(false);
	});

	it('keeps the tags it had when a load fails', async () => {
		let fail = false;
		const list = new TagList({
			counts: () => (fail ? Promise.reject(new Error('down')) : Promise.resolve(counts('cooking')))
		});
		await list.load();
		fail = true;

		await list.load();

		expect(list.tags.map((tag) => tag.name)).toEqual(['cooking']);
		expect(list.loadFailed).toBe(true);
	});

	it('drops an answer that comes after a newer one', async () => {
		const answers: Array<(value: TagCounts) => void> = [];
		const list = new TagList({
			counts: () => new Promise((resolve) => answers.push(resolve))
		});

		const older = list.load();
		const newer = list.load();
		answers[1](counts('pasta'));
		answers[0](counts('cooking'));
		await Promise.all([older, newer]);

		expect(list.tags.map((tag) => tag.name)).toEqual(['pasta']);
	});
});
