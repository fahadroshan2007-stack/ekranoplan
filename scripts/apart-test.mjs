// Checks the sums behind "Now take it apart". Run: node scripts/apart-test.mjs
import assert from 'node:assert/strict';
import { eyeDir, fitDistance, placeNames, stageEase } from '../src/apart-math.ts';
const stages = [0, 1, 1, 2];
for (const s of stages) { assert.equal(stageEase(0, s, stages), 0); assert.equal(stageEase(1, s, stages), 1); }
assert.ok(stageEase(0.3, 0, stages) > stageEase(0.3, 1, stages), 'lower stages lead');
assert.ok(stageEase(0.3, 1, stages) > 0, 'windows overlap');
assert.equal(stageEase(0.5, 3, [3]), 0.5);
assert.deepEqual(eyeDir(0, 0).map((v) => Math.round(v)), [1, 0, 0]);
assert.deepEqual(eyeDir(90, 0).map((v) => Math.round(v)), [0, 0, 1]);
// seen from starboard, a box 20 long, 4 high and 2 wide: the length decides, measured from its near face
assert.ok(Math.abs(fitDistance([-10, -2, -1], [10, 2, 1], 90, 0, 0.5, 0.5) - 21) < 1e-9);
assert.ok(fitDistance([-10, -2, -1], [10, 2, 1], 90, 0, 0.25, 0.5) > 21);
const area = { l: 0, t: 0, r: 400, b: 400 }, box = (l, t, r, b) => ({ l, t, r, b });
assert.deepEqual(placeNames([box(100, 100, 200, 140)], [[60, 20]], area), [{ x: 214, y: 110 }]);
const two = placeNames([box(100, 100, 200, 140), box(210, 100, 330, 140)], [[60, 20], [60, 20]], area);
assert.ok(two[0].x + 60 <= 100, 'a neighbour on the right sends the name to the left');
assert.ok(two[1].x >= 330);
const edge = placeNames([box(300, 380, 398, 400)], [[60, 20]], area)[0]; assert.ok(edge.x + 60 <= 400 && edge.y + 20 <= 400);
console.log('OK');
