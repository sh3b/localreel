import type { TagCount } from '#lib/api/client.ts';

// A tag as the server keeps it (Tag.parse in the domain): lowercase, without
// a leading "#", letters of any alphabet with their marks, digits, "-" and
// "_", at most 40. Here only to say why before sending; the server checks it.
const TAG = /^[\p{L}\p{M}\p{N}_-]{1,40}$/u;

// Tags whose first letters match look alike: recipe and recipes, tour and
// tours, but not dates and dating (0015).
const SAME_BEGINNING = 5;

// `note` is shown beside the tag: where it comes from, or how many videos.
export type Suggestion = { tag: string; note: string | null };

export function tagOf(text: string): string | null {
	const tag = text.trim().replace(/^#/, '').toLowerCase();
	return TAG.test(tag) ? tag : null;
}

export function looksAlike(a: string, b: string): boolean {
	const n = Math.min(SAME_BEGINNING, a.length, b.length);
	return a.slice(0, n) === b.slice(0, n);
}

// Your tags that look like what was typed, most used first, then the site's,
// each once and none already taken; the exact one first.
export function suggestTags(
	typed: string,
	yours: string[],
	site: string[],
	taken: string[]
): Suggestion[] {
	const word = typed.trim().replace(/^#/, '').toLowerCase();
	const seen = new Set(taken);
	const suggestions: Suggestion[] = [];
	for (const [tags, note] of [
		[yours, null],
		[site, 'source']
	] as const) {
		for (const tag of tags) {
			if (seen.has(tag) || !looksAlike(word, tag)) continue;
			seen.add(tag);
			suggestions.push({ tag, note });
		}
	}
	const exact = suggestions.findIndex((suggestion) => suggestion.tag === word);
	if (exact > 0) suggestions.unshift(...suggestions.splice(exact, 1));
	return suggestions;
}

// The tags a filter can narrow to, most used first, with how many videos of
// the list carry each; none already picked.
export function suggestFilter(typed: string, counts: TagCount[], picked: string[]): Suggestion[] {
	const word = typed.trim().replace(/^#/, '').toLowerCase();
	return counts
		.filter(({ name }) => !picked.includes(name) && looksAlike(word, name))
		.map(({ name, count }) => ({ tag: name, note: String(count) }));
}
