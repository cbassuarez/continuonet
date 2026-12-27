// Paths for two neighboring timing experiments that share one playback check.
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=resolve(fileURLToPath(new URL('.',import.meta.url)),'../..');
export function context(version='093'){
  const previous={ '093':'089','095':'093' }[version];
  if(!previous)throw new Error('unknown timing study');
  const target='round'+version;
  const dir=resolve(root,'pretrain',target);
  const local=resolve(root,'local',target);
  return {previous,version,target,dir,local,root};
}
