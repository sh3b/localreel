import { api, type TagCount, type TagCounts } from '#lib/api/client.ts';
import { withTimeout } from '#lib/api/timeout.ts';

export type TagServer = {
	counts: (signal: AbortSignal) => Promise<TagCounts>;
};

const fromApi: TagServer = {
	async counts(signal) {
		const { data, error } = await api.GET('/api/tags', { signal });
		if (error || !data) throw new Error('The server did not answer.');
		return data;
	}
};

// Your tags, most used first, for a tag box to suggest. Loaded each time a
// box opens, so a tag made meanwhile is in it.
export class TagList {
	tags = $state<TagCount[]>([]);
	loadFailed = $state(false);

	// Numbered, so an older answer never replaces a newer one.
	#loads = 0;
	#server: TagServer;

	constructor(server: TagServer = fromApi) {
		this.#server = server;
	}

	async load(): Promise<void> {
		this.#loads += 1;
		const load = this.#loads;
		try {
			const counts = await withTimeout((signal) => this.#server.counts(signal));
			if (load !== this.#loads) return;
			this.tags = counts.tags;
			this.loadFailed = false;
		} catch {
			if (load === this.#loads) this.loadFailed = true;
		}
	}
}
