import type { TagCount, VideoCard } from '#lib/api/client.ts';

// A tag as the server keeps it (Tag.parse in the domain): lowercase, without
// a leading "#", letters of any alphabet with their marks, digits, "-" and
// "_", at most 40. Here only to say why before sending; the server checks it.
const TAG = /^[\p{L}\p{M}\p{N}_-]{1,40}$/u;

// Tags whose first letters match look alike: recipe and recipes, tour and
// tours, but not dates and dating (0015).
const SAME_BEGINNING = 5;

// `note` is shown beside the tag: where it comes from, or how many videos.
// Picking a suggestion that `fillsBox` (a site tag) puts it in the box first,
// where your look-alike tags come before it (0015).
export type Suggestion = { tag: string; note: string | null; fillsBox: boolean };

export function tagOf(text: string): string | null {
	const tag = text.trim().replace(/^#/, '').toLowerCase();
	return TAG.test(tag) ? tag : null;
}

export function looksAlike(a: string, b: string): boolean {
	const n = Math.min(SAME_BEGINNING, a.length, b.length);
	return a.slice(0, n) === b.slice(0, n);
}

// Your tags that look like what was typed, most used first, then the site's,
// each once and none already taken. Your tag typed exactly comes first; a
// site tag never does.
export function suggestTags(
	typed: string,
	yours: string[],
	site: string[],
	taken: string[]
): Suggestion[] {
	const word = typed.trim().replace(/^#/, '').toLowerCase();
	const shown = new Set(taken);
	const suggestions: Suggestion[] = [];
	for (const tag of yours) {
		if (shown.has(tag) || !looksAlike(word, tag)) continue;
		shown.add(tag);
		const suggestion = { tag, note: null, fillsBox: false };
		if (tag === word) suggestions.unshift(suggestion);
		else suggestions.push(suggestion);
	}
	for (const tag of site) {
		if (shown.has(tag) || !looksAlike(word, tag)) continue;
		shown.add(tag);
		suggestions.push({ tag, note: 'source', fillsBox: true });
	}
	return suggestions;
}

// The tags a filter can narrow to, most used first, with how many videos of
// the list carry each; none already picked.
export function suggestFilter(typed: string, counts: TagCount[], picked: string[]): Suggestion[] {
	const word = typed.trim().replace(/^#/, '').toLowerCase();
	return counts
		.filter(({ name }) => !picked.includes(name) && looksAlike(word, name))
		.map(({ name, count }) => ({ tag: name, note: String(count), fillsBox: false }));
}

// How many of the videos carry each of their tags, most carried first.
export function countTags(videos: Array<Pick<VideoCard, 'tags'>>): TagCount[] {
	const counts = new Map<string, number>();
	for (const video of videos) {
		for (const tag of video.tags) counts.set(tag, (counts.get(tag) ?? 0) + 1);
	}
	return [...counts]
		.map(([name, count]) => ({ name, count }))
		.sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
}
