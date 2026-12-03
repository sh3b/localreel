import type { VideoSort, VideoSource } from '#lib/api/client.ts';
import type { Uploader } from '#lib/videos/stream.svelte.ts';

// Checked here because the API refuses a site it doesn't know. An object, so
// the build fails when the API gains a site missing here.
const SOURCES: Record<VideoSource, true> = {
	YOUTUBE: true,
	TIKTOK: true,
	FACEBOOK: true,
	INSTAGRAM: true
};

export function listFrom(link: URLSearchParams): { sort: VideoSort; uploader: Uploader | null } {
	const sort = link.get('sort') === 'oldest' ? 'oldest' : 'newest';
	const source = link.get('source');
	const uploaderId = link.get('uploader_id');
	if (!source || !uploaderId || !isVideoSource(source)) return { sort, uploader: null };
	return { sort, uploader: { source, uploader_id: uploaderId, name: null } };
}

export function listParams(sort: VideoSort, uploader: Uploader | null): URLSearchParams {
	const params = new URLSearchParams();
	if (sort !== 'newest') params.set('sort', sort);
	if (uploader) {
		params.set('source', uploader.source);
		params.set('uploader_id', uploader.uploader_id);
	}
	return params;
}

function isVideoSource(value: string): value is VideoSource {
	return Object.hasOwn(SOURCES, value);
}
