import type { VideoKind, VideoSort, VideoSource } from '#lib/api/client.ts';

// The same id on another site is someone else. `name` is null from an address.
export type Uploader = { source: VideoSource; uploader_id: string; name: string | null };

// Which videos are shown, and in what order: Shorts (tall or square) or
// Videos (wide), everyone's or one uploader's, those carrying every tag in
// `tags`, or the untagged ones. Like the order, the kind is not a filter:
// showing every video keeps both.
export type VideoList = {
	sort: VideoSort;
	kind: VideoKind;
	uploader: Uploader | null;
	tags: string[];
	untagged: boolean;
};

export const ALL_VIDEOS: VideoList = {
	sort: 'newest',
	kind: 'short',
	uploader: null,
	tags: [],
	untagged: false
};

export function isFiltered(list: VideoList): boolean {
	return list.uploader !== null || list.tags.length > 0 || list.untagged;
}

// The list's kind and filters as GET /api/videos and GET /api/tags take them.
export function listQuery({ kind, uploader, tags, untagged }: VideoList): {
	kind: VideoKind;
	source: VideoSource | null;
	uploader_id: string | null;
	tag: string[] | null;
	untagged: boolean;
} {
	return {
		kind,
		source: uploader?.source ?? null,
		uploader_id: uploader?.uploader_id ?? null,
		tag: tags.length > 0 ? tags : null,
		untagged
	};
}
