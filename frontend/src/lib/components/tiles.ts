import type { VideoKind } from '#lib/api/client.ts';

// A tile's proportion: tall among Shorts, wide among Videos (the Library's
// tiles and the Feed's filmstrip).
export const tileAspect: Record<VideoKind, string> = {
	short: 'aspect-[3/4]',
	video: 'aspect-video'
};
