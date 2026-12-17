// Use the separately installed ChipTune Hero fixture validator, MIDI exporter,
// and speaker renderer. Work from local input and write only this review's files.
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [hero, specPath, output] = process.argv.slice(2);
if (!output) throw Error('Usage: render-hero.mjs HERO_ROOT SPEC.json OUTPUT');
const {midi, render, wav} = await import(pathToFileURL(resolve(hero, 'public/modules/synth.mjs')));
const {validateFixture} = await import(pathToFileURL(resolve(hero, 'public/modules/fixtures.mjs')));
const {fixtures} = JSON.parse(await readFile(specPath, 'utf8'));
await mkdir(output, {recursive: true});
for (const item of fixtures) {
  if (!/^[a-z0-9-]+$/.test(item.name)) throw Error('Unsafe output name');
  const fixture = validateFixture(item.fixture);
  await writeFile(join(output, item.name + '.mid'), midi(fixture, true));
  if (item.preview) {
    await writeFile(join(output, item.name + '.wav'), wav(render(fixture, 'speaker', 0, true)));
  }
}
