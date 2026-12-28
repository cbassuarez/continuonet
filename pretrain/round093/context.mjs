// Paths for successive listening experiments that share one playback check.
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=resolve(fileURLToPath(new URL('.',import.meta.url)),'../..');
export function context(version='093'){
  const previous={ '093':'089','095':'093','104':'095','106':'104','107':'106','110':'107','113':'110','114':'113','115':'114','117':'115','119':'117','122':'119','128':'122','138':'128','146':'138','148':'146','152':'148','158':'152','161':'158','165':'161','172':'165' }[version];
  if(!previous)throw new Error('unknown listening study');
  const target='round'+version;
  const dir=resolve(root,'pretrain',target);
  const local=resolve(root,'local',target);
  return {previous,version,target,dir,local,root};
}
