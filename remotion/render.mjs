import {readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';

const root = fileURLToPath(new URL('.', import.meta.url));
const [plan, output, board, staging, layout] = process.argv.slice(2);
if (!plan || !output || !board || !staging) {
  throw new Error('Usage: node remotion/render.mjs <timeline.json> <output.mp4> <board.tsx> <staging-dir> [layout.tsx]');
}
const timeline = JSON.parse(await readFile(resolve(plan), 'utf8'));
const inputProps = {timeline};
const entryPoint = resolve(staging, 'entry.tsx');
await writeFile(entryPoint,
  "import {registerRoot} from 'remotion';\n" +
  `import Board from ${JSON.stringify(resolve(board))};\n` +
  `import {createEpisodeRoot} from ${JSON.stringify(resolve(root, 'src/index.tsx'))};\n` +
  (layout ? `import Layout from ${JSON.stringify(resolve(layout))};\n` : '') +
  (layout ? 'registerRoot(createEpisodeRoot(Board, Layout));\n' : 'registerRoot(createEpisodeRoot(Board));\n'));

const serveUrl = await bundle({
  entryPoint,
  publicDir: resolve(staging, 'public'),
  outDir: resolve(staging, 'bundle'),
});
const browserExecutable = process.env.PRODUCIO_CHROME || undefined;
const composition = await selectComposition({serveUrl, id: 'MathEpisode', inputProps, browserExecutable});
let lastBucket = -1;
await renderMedia({
  serveUrl, composition, inputProps, browserExecutable,
  outputLocation: resolve(output), codec: 'h264', pixelFormat: 'yuv420p',
  audioBitrate: '120k', sampleRate: 48000, crf: 19, x264Preset: 'fast',
  enforceAudioTrack: true, concurrency: 4, logLevel: 'warn',
  onProgress: ({progress}) => {
    const bucket = Math.floor(progress * 4);
    if (bucket > lastBucket) {
      lastBucket = bucket;
      console.log(`Remotion ${bucket * 25}% (${composition.durationInFrames} frames)`);
    }
  },
});
