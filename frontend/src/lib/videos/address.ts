import type { VideoSource } from '#lib/api/client.ts';
import { tagOf } from '#lib/tags/tags.ts';
import type { Uploader, VideoList } from '#lib/videos/list.ts';

// Checked here because the API refuses a site it doesn't know. An object, so
// the build fails when the API gains a site missing here.
const SOURCES: Record<VideoSource, true> = {
	YOUTUBE: true,
	TIKTOK: true,
	FACEBOOK: true,
	INSTAGRAM: true
};

// What an address names that cannot be read is left out: a site the API does
// not know, an uploader without an id, a word that is no tag. With tags,
// `untagged` is left out too, as the API would refuse both.
export function listFrom(link: URLSearchParams): VideoList {
	const sort = link.get('sort') === 'oldest' ? 'oldest' : 'newest';
	const kind = link.get('kind') === 'video' ? 'video' : 'short';
	const tags: string[] = [];
	for (const text of link.getAll('tag')) {
		const tag = tagOf(text);
		if (tag !== null && !tags.includes(tag)) tags.push(tag);
	}
	tags.sort();
	const untagged = tags.length === 0 && link.get('untagged') === 'true';
	const source = link.get('source');
	const uploaderId = link.get('uploader_id');
	let uploader: Uploader | null = null;
	if (source && uploaderId && isVideoSource(source)) {
		uploader = { source, uploader_id: uploaderId, name: null };
	}
	return { sort, kind, uploader, tags, untagged };
}

export function listParams({ sort, kind, uploader, tags, untagged }: VideoList): URLSearchParams {
	const params = new URLSearchParams();
	if (sort !== 'newest') params.set('sort', sort);
	if (kind !== 'short') params.set('kind', kind);
	if (uploader) {
		params.set('source', uploader.source);
		params.set('uploader_id', uploader.uploader_id);
	}
	for (const tag of tags) params.append('tag', tag);
	if (untagged) params.set('untagged', 'true');
	return params;
}

function isVideoSource(value: string): value is VideoSource {
	return Object.hasOwn(SOURCES, value);
}
