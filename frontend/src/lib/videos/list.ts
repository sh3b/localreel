import type { VideoSort, VideoSource } from '#lib/api/client.ts';

// The same id on another site is someone else. `name` is null from an address.
export type Uploader = { source: VideoSource; uploader_id: string; name: string | null };

// Which videos are shown, and in what order: everyone's or one uploader's,
// those carrying every tag in `tags`, or the untagged ones.
export type VideoList = {
	sort: VideoSort;
	uploader: Uploader | null;
	tags: string[];
	untagged: boolean;
};

export const ALL_VIDEOS: VideoList = { sort: 'newest', uploader: null, tags: [], untagged: false };

export function isFiltered(list: VideoList): boolean {
	return list.uploader !== null || list.tags.length > 0 || list.untagged;
}

// The list's filters as GET /api/videos and GET /api/tags take them.
export function listQuery({ uploader, tags, untagged }: VideoList): {
	source: VideoSource | null;
	uploader_id: string | null;
	tag: string[] | null;
	untagged: boolean;
} {
	return {
		source: uploader?.source ?? null,
		uploader_id: uploader?.uploader_id ?? null,
		tag: tags.length > 0 ? tags : null,
		untagged
	};
}
