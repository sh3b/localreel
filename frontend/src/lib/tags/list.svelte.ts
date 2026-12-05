import { api, type TagCount, type TagCounts } from '#lib/api/client.ts';
import { withTimeout } from '#lib/api/timeout.ts';
import { listQuery, type VideoList } from '#lib/videos/list.ts';

export type TagServer = {
	// Within this list, or of every ready video.
	counts: (list: VideoList | null, signal: AbortSignal) => Promise<TagCounts>;
};

const fromApi: TagServer = {
	async counts(list, signal) {
		const query = list ? listQuery(list) : {};
		const { data, error } = await api.GET('/api/tags', { params: { query }, signal });
		if (error || !data) throw new Error('The server did not answer.');
		return data;
	}
};

// Your tags, most used first, with how many videos carry each, and how many
// videos there are and have no tags: within a list, or of every ready video.
export class TagList {
	tags = $state<TagCount[]>([]);
	videos = $state(0);
	untagged = $state(0);
	loadFailed = $state(false);

	// Numbered, so an older answer never replaces a newer one.
	#loads = 0;
	#server: TagServer;

	constructor(server: TagServer = fromApi) {
		this.#server = server;
	}

	async load(list: VideoList | null): Promise<void> {
		this.#loads += 1;
		const load = this.#loads;
		try {
			const counts = await withTimeout((signal) => this.#server.counts(list, signal));
			if (load !== this.#loads) return;
			this.tags = counts.tags;
			this.videos = counts.videos;
			this.untagged = counts.untagged;
			this.loadFailed = false;
		} catch {
			if (load === this.#loads) this.loadFailed = true;
		}
	}
}
