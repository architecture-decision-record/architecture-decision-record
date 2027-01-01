// The language picker matches pages by peer id, so a blank id sends readers to
// the locale's home page (src/lib/locale-nav.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const peers = JSON.parse(readFileSync(new URL('../src/lib/locale-peers.json', import.meta.url), 'utf8'));

test('every locale has the same non-empty peer ids as en-001', () => {
	const ids = (/** @type {string} */ slug) => Object.values(peers[slug]).sort();
	const expected = ids('en-001');
	assert.ok(expected.every(Boolean), 'blank peer id in en-001');
	assert.equal(new Set(expected).size, expected.length, 'duplicate peer id in en-001');
	for (const slug of Object.keys(peers)) assert.deepEqual(ids(slug), expected, slug);
});
