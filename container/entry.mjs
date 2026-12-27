import {runtimeEnvironment} from './config.mjs';
try {
  process.execve('/init', ['/init'], runtimeEnvironment(process.env));
} catch {
  console.error('Karakeep Lite: private instance configuration is missing, invalid, or awaiting initialization. See LITE.md; no application listener was started.');
  process.exit(78);
}
