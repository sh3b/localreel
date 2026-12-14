import createClient from 'openapi-fetch';
import type { components, paths } from './schema.d.ts';

// The UI calls the API on its own origin; nginx, or the Vite dev server,
// passes /api on to uvicorn.
export const api = createClient<paths>();

export type QueueItem = components['schemas']['QueueItem'];
export type QueuePage = components['schemas']['QueuePage'];
export type SubmitResult = components['schemas']['SubmitResult'];
export type TagCount = components['schemas']['TagCount'];
export type TagCounts = components['schemas']['TagCounts'];
export type VideoCard = components['schemas']['VideoCard'];
export type VideoKind = components['schemas']['VideoKind'];
export type VideoShape = components['schemas']['VideoShape'];
export type VideoPage = components['schemas']['VideoPage'];
export type VideoSort = components['schemas']['VideoSort'];
export type VideoSource = components['schemas']['VideoSource'];
