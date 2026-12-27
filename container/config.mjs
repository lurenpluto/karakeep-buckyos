import fs from 'node:fs';
import path from 'node:path';

export function runtimeEnvironment(env) {
  const data = env.BUCKYOS_DATA_DIR;
  if (!data || !path.isAbsolute(data)) throw new Error('BUCKYOS_DATA_DIR must be an absolute persistent directory');
  const directory = path.join(data, '.buckyos');
  const file = path.join(directory, 'instance.json');
  for (const p of [directory, file]) {
    const stat = fs.lstatSync(p);
    if (stat.isSymbolicLink() || (stat.mode & 0o077)) throw new Error('Instance configuration must be private and must not be a symlink');
  }
  const config = JSON.parse(fs.readFileSync(file, 'utf8'));
  if (config.version !== 1 || !/^[a-f0-9]{64}$/.test(config.secret ?? '')) throw new Error('Invalid instance configuration version or secret');
  const url = new URL(config.origin);
  if (url.origin !== config.origin || url.username || url.password ||
      !(url.protocol === 'https:' || (url.protocol === 'http:' && url.hostname === '127.0.0.1')))
    throw new Error('Origin must be HTTPS or a local loopback HTTP origin');
  const bootstrap = config.phase === 'bootstrap' && env.KK_PRIVATE_BOOTSTRAP === '1';
  if (!bootstrap && !['closing', 'ready'].includes(config.phase)) throw new Error('Owner initialization required; use the private initializer before exposing the service');
  const result = {...env, DATA_DIR: data, NEXTAUTH_URL: config.origin, NEXTAUTH_SECRET: config.secret,
    DISABLE_SIGNUPS: bootstrap ? 'false' : 'true', S6_KEEP_ENV: '1', OCR_LANGS: '', DISABLE_NEW_RELEASE_CHECK: 'true',
    CRAWLER_VIDEO_DOWNLOAD: 'false', CRAWLER_VIDEO_DOWNLOAD_ON_DEMAND: 'false', CRAWLER_FULL_PAGE_ARCHIVE: 'false',
    CRAWLER_ENABLE_ADBLOCKER: 'false', CRAWLER_NUM_WORKERS: '1'};
  for (const key of ['MEILI_ADDR', 'MEILI_MASTER_KEY', 'BROWSER_WEB_URL', 'BROWSER_WEBSOCKET_URL',
    'OPENAI_API_KEY', 'OLLAMA_BASE_URL', 'KK_PRIVATE_BOOTSTRAP']) delete result[key];
  return result;
}
