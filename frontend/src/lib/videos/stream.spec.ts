import { afterEach, describe, expect, it, vi } from 'vitest';
import type { VideoCard, VideoPage } from '#lib/api/client.ts';
import { ALL_VIDEOS, type Uploader, type VideoList } from '#lib/videos/list.ts';
import { VideoStream, type PageRequest } from './stream.svelte.ts';

// A video's id is a UUID; the number is its last part.
function id(n: number): string {
	return `00000000-0000-7000-8000-${String(n).padStart(12, '0')}`;
}

function card(n: number): VideoCard {
	return {
		id: id(n),
		title: `Video ${n}`,
		uploader: null,
		uploader_url: null,
		uploader_id: null,
		tags: [],
		source_tags: [],
		duration_sec: 10,
		width: 1080,
		height: 1920,
		shape: 'portrait',
		source: 'YOUTUBE',
		source_url: `https://youtu.be/${n}`,
		saved_at: '2026-11-01T00:00:00Z',
		playback_url: `/media/${n}.webm`,
		thumbnail_url: `/media/${n}.webp`
	};
}

// A server holding `total` videos, answering like GET /videos and
// GET /videos/{id}.
function fakeServer(total: number) {
	const requests: PageRequest[] = [];
	const all = Array.from({ length: total }, (_, i) => card(i));
	function page(request: PageRequest): Promise<VideoPage> {
		requests.push(request);
		if (request.before) {
			const end = all.findIndex((c) => c.id === request.before);
			const items = all.slice(Math.max(0, end - request.limit), end);
			const more = end - request.limit > 0;
			return Promise.resolve({ items, next_cursor: more ? items[0].id : null });
		}
		const start = request.after ? all.findIndex((c) => c.id === request.after) + 1 : 0;
		const items = all.slice(start, start + request.limit);
		const more = start + request.limit < all.length;
		return Promise.resolve({ items, next_cursor: more ? items[items.length - 1].id : null });
	}
	function video(id: string): Promise<VideoCard | null> {
		return Promise.resolve(all.find((c) => c.id === id) ?? null);
	}
	function remove(id: string): Promise<void> {
		all.splice(
			all.findIndex((c) => c.id === id),
			1
		);
		return Promise.resolve();
	}
	// A video that became ready: the newest, so first in the default order.
	function add(n: number) {
		all.unshift(card(n));
	}
	function changeTags(): Promise<void> {
		return Promise.resolve();
	}
	return { page, video, remove, changeTags, add, requests };
}

// For a test's own `page`: the server's other calls, doing nothing.
const otherCalls = {
	video: () => Promise.resolve(null),
	remove: () => Promise.resolve(),
	changeTags: () => Promise.resolve()
};

const JAWED: Uploader = {
	source: 'YOUTUBE',
	uploader_id: 'UC4QobU6STFB0P71PMvOGN5A',
	name: 'jawed'
};

// Its one video names JAWED differently, as after a rename.
const renamed = {
	...otherCalls,
	page: (): Promise<VideoPage> =>
		Promise.resolve({ items: [{ ...card(1), uploader: 'Jawed Karim' }], next_cursor: null })
};

const NEWEST: VideoList = ALL_VIDEOS;
const OLDEST: VideoList = { ...ALL_VIDEOS, sort: 'oldest' };

describe('VideoStream', () => {
	afterEach(() => {
		vi.useRealTimers();
	});

	it('loads the first page once and knows when the list is complete', async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);

		await stream.ensureLoaded();
		await stream.ensureLoaded();

		expect(stream.items).toHaveLength(5);
		expect(stream.complete).toBe(true);
		expect(server.requests).toHaveLength(1);
	});

	it('loads the next page from the cursor when the feed nears the end', async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();

		await stream.go(21);

		expect(stream.items).toHaveLength(30);
		expect(server.requests[1].after).toBe(id(23));
		expect(stream.complete).toBe(true);
	});

	it('keeps the position inside the list', async () => {
		const stream = new VideoStream(fakeServer(3));
		await stream.ensureLoaded();

		await stream.step(-1);
		expect(stream.position).toBe(0);

		await stream.go(10);
		expect(stream.position).toBe(2);
		expect(stream.atEnd).toBe(true);
	});

	it('starts over in the new order', async () => {
		const server = fakeServer(3);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		await stream.go(2);

		await stream.restart(OLDEST);

		expect(stream.position).toBe(0);
		expect(server.requests.at(-1)).toMatchObject({ sort: 'oldest', after: null });
	});

	it("starts over on one uploader's videos and asks only for theirs from then on", async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);

		await stream.restart({ ...NEWEST, uploader: JAWED });
		await stream.go(25);
		await stream.refresh();

		expect(stream.list.uploader).toEqual(JAWED);
		expect(server.requests.map((request) => request.uploader)).toEqual([JAWED, JAWED, JAWED]);
	});

	it('opens the list shown by loading its first page again', async () => {
		const server = fakeServer(3);
		const stream = new VideoStream(server);
		await stream.restart({ ...OLDEST, uploader: JAWED });
		server.add(9);

		await stream.open({ ...OLDEST, uploader: { ...JAWED, name: null } });

		expect(stream.items[0].id).toBe(id(9));
		expect(stream.list.uploader).toEqual(JAWED);
		expect(server.requests).toHaveLength(2);
	});

	it('opens another list from the top', async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);
		await stream.restart({ ...NEWEST, uploader: JAWED });
		await stream.go(25);

		await stream.open(NEWEST);

		expect(stream.position).toBe(0);
		expect(stream.list.uploader).toBeNull();
		expect(server.requests.at(-1)).toMatchObject({ uploader: null, after: null });
	});

	it('opens the other kind from the top', async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);
		await stream.restart(NEWEST);
		await stream.go(5);

		await stream.open({ ...NEWEST, kind: 'video' });

		expect(stream.position).toBe(0);
		expect(stream.list.kind).toBe('video');
		expect(server.requests.at(-1)).toMatchObject({ kind: 'video', after: null });
	});

	it('reports nothing for a link whose list was replaced before it failed', async () => {
		const server = fakeServer(30);
		const link = Promise.withResolvers<VideoCard | null>();
		const stream = new VideoStream({ ...server, video: () => link.promise });

		const opened = stream.openAt(id(30), NEWEST);
		await stream.restart({ ...NEWEST, kind: 'video' });
		link.reject(new Error('down'));

		expect(await opened).toBe('shown');
		expect(stream.loadFailed).toBe(false);
	});

	it('names the uploader by the name that was tapped', async () => {
		const stream = new VideoStream(renamed);

		await stream.restart({ ...NEWEST, uploader: JAWED });

		expect(stream.uploaderName).toBe('jawed');
	});

	it('names an uploader from an address by their first video', async () => {
		const stream = new VideoStream(renamed);

		await stream.restart({ ...NEWEST, uploader: { ...JAWED, name: null } });

		expect(stream.uploaderName).toBe('Jawed Karim');
	});

	it('names no uploader while showing everyone', async () => {
		const stream = new VideoStream(renamed);

		await stream.restart(NEWEST);

		expect(stream.uploaderName).toBeNull();
	});

	it('shows a video that became ready after the list was loaded', async () => {
		const server = fakeServer(3);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		server.add(99);

		await stream.refresh();

		expect(stream.items.map((v) => v.id)).toEqual([id(99), id(0), id(1), id(2)]);
		expect(stream.complete).toBe(true);
	});

	it('stays on the video shown when the list is loaded again', async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		await stream.go(2);
		server.add(99);

		await stream.refresh();

		expect(stream.current?.id).toBe(id(2));
	});

	it('stays on a video opened while the list was loading again', async () => {
		const server = fakeServer(5);
		const answers: Array<() => void> = [];
		const stream = new VideoStream({
			...otherCalls,
			page: (request) => new Promise((resolve) => answers.push(() => resolve(server.page(request))))
		});
		const loaded = stream.ensureLoaded();
		answers.shift()?.();
		await loaded;

		const refreshed = stream.refresh();
		await stream.go(3);
		answers.shift()?.();
		await refreshed;

		expect(stream.current?.id).toBe(id(3));
	});

	it('starts at the top when the video shown is past the first page', async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		await stream.go(26);

		await stream.refresh();

		expect(stream.items).toHaveLength(24);
		expect(stream.position).toBe(0);
	});

	it('keeps the list it has when loading it again fails', async () => {
		const server = fakeServer(3);
		let fail = false;
		const stream = new VideoStream({
			...otherCalls,
			page: (request) =>
				fail ? Promise.reject(new Error('The server did not answer.')) : server.page(request)
		});
		await stream.ensureLoaded();
		fail = true;

		await stream.refresh();

		expect(stream.items).toHaveLength(3);
		expect([stream.loadFailed, stream.loading]).toEqual([true, false]);
	});

	it('keeps only the new order when restarted while a page is still loading', async () => {
		const answers: Array<() => void> = [];
		const all = fakeServer(3);
		const stream = new VideoStream({
			...otherCalls,
			page: (request) => new Promise((resolve) => answers.push(() => resolve(all.page(request))))
		});

		const first = stream.restart(NEWEST);
		const second = stream.restart(OLDEST);
		answers.forEach((answer) => answer());
		await Promise.all([first, second]);

		expect(all.requests.map((r) => r.sort)).toEqual(['newest', 'oldest']);
		expect(stream.items).toHaveLength(3);
		expect(stream.list.sort).toBe('oldest');
		expect(stream.loading).toBe(false);
		expect(stream.loadFailed).toBe(false);
	});

	it('finishes a move past the last loaded video once the next page is in', async () => {
		const server = fakeServer(30);
		let failNext = false;
		const stream = new VideoStream({
			...otherCalls,
			page: (request) => {
				if (failNext) {
					failNext = false;
					return Promise.reject(new Error('The server did not answer.'));
				}
				return server.page(request);
			}
		});
		await stream.ensureLoaded();
		failNext = true;
		await stream.go(23);

		await stream.step(1);

		expect(stream.items).toHaveLength(30);
		expect(stream.position).toBe(24);
	});

	it('finishes a move past the last loaded video while that page is loading', async () => {
		const server = fakeServer(30);
		const answers: Array<() => void> = [];
		const stream = new VideoStream({
			...otherCalls,
			page: (request) => new Promise((resolve) => answers.push(() => resolve(server.page(request))))
		});
		const loaded = stream.ensureLoaded();
		answers.shift()?.();
		await loaded;

		const prefetch = stream.go(23);
		const skip = stream.step(1);
		answers.shift()?.();
		await Promise.all([prefetch, skip]);

		expect(stream.items).toHaveLength(30);
		expect(stream.position).toBe(24);
	});

	it('keeps what it has and reports when a page fails', async () => {
		const stream = new VideoStream({
			...otherCalls,
			page: () => Promise.reject(new Error('The server did not answer.'))
		});

		await stream.ensureLoaded();

		expect(stream.items).toHaveLength(0);
		expect(stream.loadFailed).toBe(true);
		expect(stream.loading).toBe(false);
	});

	it('removes a video and stays on the one shown', async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		await stream.go(3);

		await stream.remove(id(1));

		expect(stream.items.map((v) => v.id)).toEqual([id(0), id(2), id(3), id(4)]);
		expect(stream.current?.id).toBe(id(3));
		expect(stream.removing).toBe(false);
	});

	it('shows the next video after removing the one shown, or the last one at the end', async () => {
		const stream = new VideoStream(fakeServer(3));
		await stream.ensureLoaded();
		await stream.go(1);

		await stream.remove(id(1));
		expect(stream.current?.id).toBe(id(2));

		await stream.remove(id(2));
		expect(stream.current?.id).toBe(id(0));
	});

	it('loads the next page when a removal leaves the list short', async () => {
		const server = fakeServer(30);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();
		await stream.go(20);
		expect(stream.items).toHaveLength(24);

		await stream.remove(id(20));

		expect(stream.items).toHaveLength(29);
		expect(stream.current?.id).toBe(id(21));
	});

	it('keeps the video and reports when the server does not remove it', async () => {
		const stream = new VideoStream({
			...fakeServer(3),
			remove: () => Promise.reject(new Error('The server did not remove it.'))
		});
		await stream.ensureLoaded();

		await stream.remove(id(1));

		expect(stream.items).toHaveLength(3);
		expect([stream.removeFailed, stream.removing]).toEqual([true, false]);
	});

	it('gives up on a remove the server never answers', async () => {
		vi.useFakeTimers();
		const stream = new VideoStream({
			...fakeServer(3),
			remove: (_id, signal) =>
				new Promise((_, reject) => {
					signal.addEventListener('abort', () => reject(new Error('aborted')));
				})
		});
		await stream.ensureLoaded();

		const removed = stream.remove(id(1));
		await vi.advanceTimersByTimeAsync(10_000);
		await removed;

		expect([stream.removeFailed, stream.removing]).toEqual([true, false]);
		expect(stream.items).toHaveLength(3);
	});

	it('gives up on a page the server never answers', async () => {
		vi.useFakeTimers();
		const stream = new VideoStream({
			...otherCalls,
			page: (_request, signal) =>
				new Promise((_, reject) => {
					signal.addEventListener('abort', () => reject(new Error('aborted')));
				})
		});

		const loaded = stream.ensureLoaded();
		await vi.advanceTimersByTimeAsync(10_000);
		await loaded;

		expect(stream.loadFailed).toBe(true);
		expect(stream.loading).toBe(false);
	});

	it('opens at a video in the middle, with the videos before and after it', async () => {
		const server = fakeServer(60);
		const stream = new VideoStream(server);

		const opened = await stream.openAt(id(30), NEWEST);

		expect(opened).toBe('shown');
		expect(stream.current?.id).toBe(id(30));
		expect(stream.items.map((v) => v.id)).toEqual(Array.from({ length: 49 }, (_, i) => id(i + 6)));
		expect(stream.fromStart).toBe(false);
		expect(server.requests.map((r) => [r.after, r.before])).toEqual([
			[id(30), null],
			[null, id(30)]
		]);
	});

	it('loads earlier videos when the feed nears the start, and stays on its video', async () => {
		const server = fakeServer(60);
		const stream = new VideoStream(server);
		await stream.openAt(id(30), NEWEST);

		await stream.go(1);

		expect(stream.current?.id).toBe(id(7));
		expect(stream.items[0].id).toBe(id(0));
		expect(stream.fromStart).toBe(true);
	});

	it('finishes a move before the first loaded video once the page before is in', async () => {
		const server = fakeServer(30);
		let failEarlier = true;
		const stream = new VideoStream({
			...server,
			page: (request) => {
				if (request.before && failEarlier) {
					failEarlier = false;
					return Promise.reject(new Error('The server did not answer.'));
				}
				return server.page(request);
			}
		});
		await stream.openAt(id(10), NEWEST);
		expect(stream.position).toBe(0);
		expect(stream.earlierFailed).toBe(true);

		await stream.step(-1);

		expect(stream.current?.id).toBe(id(9));
		expect(stream.earlierFailed).toBe(false);
	});

	it('takes no earlier page that lands after a reload from the top', async () => {
		const server = fakeServer(60);
		const answers: Array<() => void> = [];
		let failEarlier = true;
		const stream = new VideoStream({
			...server,
			page: (request) => {
				if (request.before && failEarlier) {
					failEarlier = false;
					return Promise.reject(new Error('The server did not answer.'));
				}
				if (!answers.length && !request.before && request.after) return server.page(request);
				return new Promise((resolve) => answers.push(() => resolve(server.page(request))));
			}
		});
		await stream.openAt(id(30), NEWEST);

		// The reload from the top is asked first, the page before right after.
		const refreshed = stream.refresh();
		const moved = stream.step(-1);
		await vi.waitFor(() => expect(answers).toHaveLength(2));
		answers.forEach((answer) => answer());
		await Promise.all([refreshed, moved]);

		const ids = stream.items.map((v) => v.id);
		expect(ids).toHaveLength(new Set(ids).size);
		expect(stream.fromStart).toBe(true);
	});

	it('takes an id that is not a video as gone, without asking the server', async () => {
		const server = fakeServer(5);
		const video = vi.fn(server.video);
		const stream = new VideoStream({ ...server, video });

		expect(await stream.openAt('queue', NEWEST)).toBe('gone');

		expect(video).not.toHaveBeenCalled();
		await vi.waitFor(() => expect(stream.current?.id).toBe(id(0)));
	});

	it('moves to a video it has loaded already', async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();

		const opened = await stream.openAt(id(3), NEWEST);

		expect(opened).toBe('shown');
		expect(stream.current?.id).toBe(id(3));
		expect(server.requests).toHaveLength(1);
	});

	it('loads the video again in the order asked', async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();

		await stream.openAt(id(3), OLDEST);

		expect(stream.list.sort).toBe('oldest');
		expect(server.requests.at(-1)?.sort).toBe('oldest');
	});

	it("loads the video again among one uploader's videos", async () => {
		const server = fakeServer(5);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();

		await stream.openAt(id(3), { ...NEWEST, uploader: JAWED });

		expect(stream.list.uploader).toEqual(JAWED);
		expect(server.requests.slice(1).map((request) => request.uploader)).toEqual([JAWED, JAWED]);
	});

	it('starts at the top when the video is gone', async () => {
		const stream = new VideoStream(fakeServer(5));

		const opened = await stream.openAt('019a0000-0000-7000-8000-000000000000', NEWEST);

		expect(opened).toBe('gone');
		await vi.waitFor(() => expect(stream.current?.id).toBe(id(0)));
		expect(stream.fromStart).toBe(true);
	});

	it('drops an earlier page that answers after a restart', async () => {
		const server = fakeServer(60);
		const answers: Array<() => void> = [];
		const stream = new VideoStream({
			...server,
			page: (request) =>
				request.before
					? new Promise((resolve) => answers.push(() => resolve(server.page(request))))
					: server.page(request)
		});
		const opened = stream.openAt(id(30), NEWEST);
		await vi.waitFor(() => expect(answers).toHaveLength(1));

		await stream.restart(NEWEST);
		answers.shift()?.();
		await opened;

		expect(stream.items[0].id).toBe(id(0));
		expect(stream.current?.id).toBe(id(0));
	});

	it('runs from the first video again once loaded from the top', async () => {
		const stream = new VideoStream(fakeServer(60));
		await stream.openAt(id(30), NEWEST);

		await stream.refresh();

		expect(stream.fromStart).toBe(true);
		expect(stream.current?.id).toBe(id(0));
	});

	it('still loads earlier videos after a reload from the top fails', async () => {
		const server = fakeServer(60);
		let failTop = false;
		const answers: Array<() => void> = [];
		const stream = new VideoStream({
			...server,
			page: (request) => {
				if (failTop && !request.after && !request.before) {
					return Promise.reject(new Error('The server did not answer.'));
				}
				if (request.before && !answers.length && failTop) {
					return new Promise((resolve) => answers.push(() => resolve(server.page(request))));
				}
				return server.page(request);
			}
		});
		await stream.openAt(id(30), NEWEST);
		await stream.go(30);
		failTop = true;
		const earlier = stream.loadEarlier();

		await stream.refresh();
		answers.forEach((answer) => answer());
		await earlier;
		await stream.go(0);

		expect(stream.fromStart).toBe(true);
		expect(stream.items[0].id).toBe(id(0));
	});

	it('reports a failed page before the list only near its start', async () => {
		const server = fakeServer(60);
		const stream = new VideoStream({
			...server,
			page: (request) =>
				request.before
					? Promise.reject(new Error('The server did not answer.'))
					: server.page(request)
		});
		await stream.openAt(id(30), NEWEST);
		expect([stream.earlierFailed, stream.nearStart]).toEqual([true, true]);

		await stream.go(10);

		expect(stream.nearStart).toBe(false);
	});

	it('shows a tag change at once and keeps it once saved', async () => {
		const server = fakeServer(3);
		const stream = new VideoStream(server);
		await stream.ensureLoaded();

		const saving = stream.changeTags([id(1)], ['pasta', 'cooking'], []);

		expect(stream.items[1].tags).toEqual(['cooking', 'pasta']);
		await saving;
		expect(stream.items[1].tags).toEqual(['cooking', 'pasta']);
		expect(stream.tagChangeFailed).toBe(false);
	});

	it('takes back only what a refused change did', async () => {
		let refuse = false;
		const server = fakeServer(3);
		const stream = new VideoStream({
			...server,
			changeTags: () => (refuse ? Promise.reject(new Error('down')) : Promise.resolve())
		});
		await stream.ensureLoaded();
		await stream.changeTags([id(1)], ['cooking'], []);
		refuse = true;

		const refused = stream.changeTags([id(1)], ['cooking', 'pasta'], []);
		refuse = false;
		await stream.changeTags([id(1)], ['baking'], []);
		await refused;

		expect(stream.items[1].tags).toEqual(['baking', 'cooking']);
		expect(stream.tagChangeFailed).toBe(true);
	});

	it('saves a change to many videos, as many at a time as the API takes', async () => {
		const batches: number[] = [];
		const server = fakeServer(250);
		const stream = new VideoStream({
			...server,
			changeTags: (ids) => {
				batches.push(ids.length);
				return Promise.resolve();
			}
		});
		await stream.ensureLoaded();
		await stream.loadAll();

		await stream.changeTags(
			stream.items.map((video) => video.id),
			['pasta'],
			[]
		);

		expect(batches).toEqual([100, 100, 50]);
		expect(stream.items.every((video) => video.tags.includes('pasta'))).toBe(true);
	});

	it('takes back the videos a failed batch and the ones after it did not save', async () => {
		let calls = 0;
		const server = fakeServer(250);
		const stream = new VideoStream({
			...server,
			changeTags: () => (++calls === 2 ? Promise.reject(new Error('down')) : Promise.resolve())
		});
		await stream.ensureLoaded();
		await stream.loadAll();

		await stream.changeTags(
			stream.items.map((video) => video.id),
			['pasta'],
			[]
		);

		expect(calls).toBe(2);
		expect(stream.items[99].tags).toEqual(['pasta']);
		expect(stream.items[100].tags).toEqual([]);
		expect(stream.items[249].tags).toEqual([]);
		expect(stream.tagChangeFailed).toBe(true);
	});

	it('loads the whole list, before and after where it was opened', async () => {
		const stream = new VideoStream(fakeServer(60));
		await stream.openAt(id(30), NEWEST);

		const all = await stream.loadAll();

		expect(all).toBe(true);
		expect(stream.items.map((video) => video.id)).toEqual(
			Array.from({ length: 60 }, (_, n) => id(n))
		);
		expect(stream.current?.id).toBe(id(30));
	});

	it('stops loading the whole list when a page fails', async () => {
		const server = fakeServer(60);
		// Only the next request fails: the list could load on a retry.
		let failures = 0;
		const stream = new VideoStream({
			...server,
			page: (request) => (failures-- > 0 ? Promise.reject(new Error('down')) : server.page(request))
		});
		await stream.ensureLoaded();
		failures = 1;

		expect(await stream.loadAll()).toBe(false);
		expect(stream.items).toHaveLength(24);
	});

	it('stops loading the whole list when another list starts', async () => {
		const stream = new VideoStream(fakeServer(60));
		await stream.ensureLoaded();

		const loading = stream.loadAll();
		await stream.restart(OLDEST);

		expect(await loading).toBe(false);
		expect(stream.items).toHaveLength(24);
	});

	it('asks only for the videos carrying the tags of its list', async () => {
		const server = fakeServer(3);
		const stream = new VideoStream(server);

		await stream.restart({ ...NEWEST, tags: ['cooking'] });

		expect(server.requests.at(-1)).toMatchObject({ tags: ['cooking'], untagged: false });
	});

	it('opens a list with other tags as another list', async () => {
		const stream = new VideoStream(fakeServer(30));
		await stream.restart({ ...NEWEST, tags: ['cooking'] });

		await stream.open({ ...NEWEST, tags: ['cooking', 'pasta'] });
		expect(stream.list.tags).toEqual(['cooking', 'pasta']);

		await stream.open({ ...NEWEST, tags: ['baking', 'pasta'] });
		expect(stream.list.tags).toEqual(['baking', 'pasta']);
	});
});
