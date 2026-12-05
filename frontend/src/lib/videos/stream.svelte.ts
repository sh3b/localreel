import {
	api,
	type VideoCard,
	type VideoPage,
	type VideoSort,
	type VideoSource
} from '#lib/api/client.ts';
import { withTimeout } from '#lib/api/timeout.ts';

// The same id on another site is someone else. `name` is null from an address.
export type Uploader = { source: VideoSource; uploader_id: string; name: string | null };

// `after` pages forward and `before` back; at most one of them is set.
export type PageRequest = {
	sort: VideoSort;
	uploader: Uploader | null;
	after: string | null;
	before: string | null;
	limit: number;
};

// What opening a link did: showed the video, found it gone, or could not ask.
export type Opened = 'shown' | 'gone' | 'failed';

export type StreamServer = {
	page: (request: PageRequest, signal: AbortSignal) => Promise<VideoPage>;
	// One ready video, or null when it is not one (any longer).
	video: (id: string, signal: AbortSignal) => Promise<VideoCard | null>;
	remove: (id: string, signal: AbortSignal) => Promise<void>;
	changeTags: (id: string, add: string[], remove: string[], signal: AbortSignal) => Promise<void>;
};

const PAGE_SIZE = 24;
// A video's id is a UUID. Anything else is no video, and asking for it could
// reach another endpoint (`/api/videos/queue`).
const VIDEO_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
// How close to either end of the loaded list a move loads the next page.
const NEAR = 3;

const fromApi: StreamServer = {
	async page({ sort, uploader, after, before, limit }, signal) {
		const query = {
			sort,
			after,
			before,
			limit,
			source: uploader?.source ?? null,
			uploader_id: uploader?.uploader_id ?? null
		};
		const { data, error } = await api.GET('/api/videos', {
			params: { query },
			signal
		});
		if (error || !data) throw new Error('The server did not answer.');
		return data;
	},
	async video(id, signal) {
		const { data, response } = await api.GET('/api/videos/{video_id}', {
			params: { path: { video_id: id } },
			signal
		});
		if (response.status === 404) return null;
		if (!data) throw new Error('The server did not answer.');
		return data;
	},
	async remove(id, signal) {
		const { error, response } = await api.DELETE('/api/videos/{video_id}', {
			params: { path: { video_id: id } },
			signal
		});
		// 404: someone removed it already, which is what was asked.
		if (error && response.status !== 404) throw new Error('The server did not remove it.');
	},
	async changeTags(id, add, remove, signal) {
		const { error } = await api.POST('/api/videos/tags', {
			body: { video_ids: [id], add, remove },
			signal
		});
		if (error) throw new Error('The server did not change the tags.');
	}
};

// The ready videos, all or one uploader's, in the chosen order, and the Feed's
// place in them. One shared instance, `stream`, so the Feed keeps its place
// when it is left and opened again.
export class VideoStream {
	items = $state<VideoCard[]>([]);
	sort = $state<VideoSort>('newest');
	uploader = $state<Uploader | null>(null);
	position = $state(0);
	complete = $state(false);
	// The list runs from the first video, so nothing comes before it. False
	// only after `openAt` started it in the middle.
	fromStart = $state(true);
	loading = $state(false);
	loadFailed = $state(false);
	// The page before the list failed; `loadFailed` is the page after it.
	earlierFailed = $state(false);
	removing = $state(false);
	removeFailed = $state(false);
	// The last tag change was refused and taken back.
	tagChangeFailed = $state(false);

	#cursor: string | null = null;
	#earlierCursor: string | null = null;
	#started = false;
	// Bumped by every restart. A page only lands in the list if no restart
	// happened while it loaded; otherwise it belongs to the old list.
	#generation = 0;
	// The load in flight, so a second caller can wait for it instead of
	// returning before the page is in.
	#pending: Promise<void> = Promise.resolve();
	// The same two for the page before the list.
	#loadingEarlier = false;
	#pendingEarlier: Promise<void> = Promise.resolve();
	#server: StreamServer;

	constructor(server: StreamServer = fromApi) {
		this.#server = server;
	}

	get current(): VideoCard | undefined {
		return this.items[this.position];
	}

	get next(): VideoCard | undefined {
		return this.items[this.position + 1];
	}

	// Close enough to either end of the loaded list to load the page beyond it.
	get nearEnd(): boolean {
		return this.items.length - this.position <= NEAR;
	}

	get nearStart(): boolean {
		return !this.fromStart && this.position < NEAR;
	}

	get atEnd(): boolean {
		return this.complete && this.position >= this.items.length - 1;
	}

	// The name tapped, else (from an address) the first video's.
	get uploaderName(): string | null {
		if (!this.uploader) return null;
		return this.uploader.name ?? this.items[0]?.uploader ?? null;
	}

	async ensureLoaded(): Promise<void> {
		if (!this.#started) await this.restart(this.sort, this.uploader);
	}

	async restart(sort: VideoSort, uploader: Uploader | null): Promise<void> {
		this.#reset(sort, uploader);
		await this.loadMore();
	}

	// If this is the list shown, only its first page reloads, to show new
	// videos; otherwise the list starts over.
	open(sort: VideoSort, uploader: Uploader | null): Promise<void> {
		if (this.#isShowing(sort, uploader)) return this.refresh();
		return this.restart(sort, uploader);
	}

	// Shows the video with this id, with the videos around it, in this list
	// and order. When it is gone, the list starts at the top.
	async openAt(id: string, sort: VideoSort, uploader: Uploader | null): Promise<Opened> {
		const index = this.items.findIndex((video) => video.id === id);
		if (index !== -1 && this.#isShowing(sort, uploader)) {
			await this.go(index);
			return 'shown';
		}
		this.#reset(sort, uploader);
		const generation = this.#generation;
		this.loading = true;
		let video: VideoCard | null;
		try {
			video = VIDEO_ID.test(id)
				? await withTimeout((signal) => this.#server.video(id, signal))
				: null;
		} catch {
			if (generation === this.#generation) [this.loadFailed, this.loading] = [true, false];
			return 'failed';
		}
		// A restart took over meanwhile: nothing left to report.
		if (generation !== this.#generation) return 'shown';
		this.loading = false;
		// Said before the top page lands, so the page never shows it first.
		if (video === null) {
			void this.loadMore();
			return 'gone';
		}
		this.items = [video];
		this.fromStart = false;
		this.#cursor = video.id;
		this.#earlierCursor = video.id;
		await Promise.all([this.loadMore(), this.loadEarlier()]);
		return 'shown';
	}

	#isShowing(sort: VideoSort, uploader: Uploader | null): boolean {
		return (
			this.#started &&
			this.sort === sort &&
			this.uploader?.source === uploader?.source &&
			this.uploader?.uploader_id === uploader?.uploader_id
		);
	}

	#reset(sort: VideoSort, uploader: Uploader | null): void {
		this.#started = true;
		this.#generation += 1;
		this.sort = sort;
		this.uploader = uploader;
		this.items = [];
		this.position = 0;
		this.complete = false;
		this.fromStart = true;
		this.loading = false;
		this.#loadingEarlier = false;
		this.loadFailed = false;
		this.earlierFailed = false;
		this.#cursor = null;
		this.#earlierCursor = null;
	}

	// Loads the first page again, to show videos that became ready since. The
	// list stays on screen until the new page is in, and the Feed stays on its
	// video if that one is in the new page; otherwise it starts at the top.
	refresh(): Promise<void> {
		if (!this.#started) return this.restart(this.sort, this.uploader);
		this.#generation += 1;
		// A page before the list still loading belongs to the old list.
		this.#loadingEarlier = false;
		this.#pending = this.#load(true);
		return this.#pending;
	}

	loadMore(): Promise<void> {
		if (this.complete) return Promise.resolve();
		if (!this.loading) this.#pending = this.#load(false);
		return this.#pending;
	}

	async #load(fromTop: boolean): Promise<void> {
		const generation = this.#generation;
		const after = fromTop ? null : this.#cursor;
		const request = {
			sort: this.sort,
			uploader: this.uploader,
			after,
			before: null,
			limit: PAGE_SIZE
		};
		this.loading = true;
		this.loadFailed = false;
		try {
			const page = await withTimeout((signal) => this.#server.page(request, signal));
			if (generation !== this.#generation) return;
			if (fromTop) {
				// Read now, not before the request: a tile opened meanwhile counts.
				const shown = this.current?.id;
				this.items = page.items;
				this.position = Math.max(
					0,
					page.items.findIndex((video) => video.id === shown)
				);
				this.fromStart = true;
				this.earlierFailed = false;
				this.#earlierCursor = null;
			} else {
				this.items = [...this.items, ...page.items];
			}
			this.#cursor = page.next_cursor;
			this.complete = page.next_cursor === null;
		} catch {
			if (generation !== this.#generation) return;
			this.loadFailed = true;
		} finally {
			if (generation === this.#generation) this.loading = false;
		}
	}

	// Loads the page before the list and puts it in front, moving the
	// position along so the same video stays shown.
	loadEarlier(): Promise<void> {
		if (this.fromStart) return Promise.resolve();
		if (!this.#loadingEarlier) this.#pendingEarlier = this.#loadEarlier();
		return this.#pendingEarlier;
	}

	async #loadEarlier(): Promise<void> {
		const generation = this.#generation;
		const request = {
			sort: this.sort,
			uploader: this.uploader,
			after: null,
			before: this.#earlierCursor,
			limit: PAGE_SIZE
		};
		this.#loadingEarlier = true;
		this.earlierFailed = false;
		try {
			const page = await withTimeout((signal) => this.#server.page(request, signal));
			// A reload from the top landed meanwhile: the list runs from the
			// first video now, and this page is already in it.
			if (generation !== this.#generation || this.fromStart) return;
			this.items = [...page.items, ...this.items];
			this.position += page.items.length;
			this.#earlierCursor = page.next_cursor;
			this.fromStart = page.next_cursor === null;
		} catch {
			if (generation === this.#generation) this.earlierFailed = true;
		} finally {
			if (generation === this.#generation) this.#loadingEarlier = false;
		}
	}

	// Removes the video for good. The list keeps showing the same video, or
	// the one after it if this was the one shown.
	async remove(id: string): Promise<void> {
		this.removing = true;
		this.removeFailed = false;
		try {
			await withTimeout((signal) => this.#server.remove(id, signal));
		} catch {
			this.removeFailed = true;
			return;
		} finally {
			this.removing = false;
		}
		const index = this.items.findIndex((video) => video.id === id);
		if (index === -1) return;
		this.items = this.items.filter((video) => video.id !== id);
		if (index < this.position) this.position -= 1;
		// Clamps the position, and loads more if the list got short.
		await this.go(this.position);
	}

	// Shows the change at once and saves it. If saving fails, only what this
	// change did is taken back: a change made meanwhile stays.
	async changeTags(id: string, add: string[], remove: string[]): Promise<void> {
		const before = this.items.find((video) => video.id === id)?.tags ?? [];
		const added = add.filter((tag) => !before.includes(tag));
		const removed = remove.filter((tag) => before.includes(tag));
		this.tagChangeFailed = false;
		this.#retag(id, added, removed);
		try {
			await withTimeout((signal) => this.#server.changeTags(id, add, remove, signal));
		} catch {
			this.#retag(id, removed, added);
			this.tagChangeFailed = true;
		}
	}

	#retag(id: string, add: string[], remove: string[]): void {
		this.items = this.items.map((video) => {
			if (video.id !== id) return video;
			const tags = [...video.tags, ...add.filter((tag) => !video.tags.includes(tag))];
			return { ...video, tags: tags.filter((tag) => !remove.includes(tag)).sort() };
		});
	}

	// Moves the feed, and loads the page after or before the list well before
	// it is needed.
	async go(index: number): Promise<void> {
		const target = this.#clamp(index);
		this.position = target;
		if (!this.nearEnd && !this.nearStart) return;
		const shown = this.current?.id;
		await Promise.all([this.nearEnd && this.loadMore(), this.nearStart && this.loadEarlier()]);
		// Asked to move past either end of the loaded list (its page failed or
		// is still loading): finish the move now that the page is in, unless the
		// feed moved meanwhile. A page put in front moved the position along.
		if (this.current?.id === shown) this.position = this.#clamp(index + this.position - target);
	}

	async step(delta: 1 | -1): Promise<void> {
		await this.go(this.position + delta);
	}

	#clamp(index: number): number {
		return Math.max(0, Math.min(index, this.items.length - 1));
	}
}

export const stream = new VideoStream();
