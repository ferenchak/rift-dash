// meshopt + webp, as the game's other GLBs: [Q=quality] node pack.mjs in.glb out.glb [texsize]   (v5r28: the skiff is Q=84 at 1536, 688 KB)
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,prune,weld,quantize,meshopt,textureCompress} from '@gltf-transform/functions';import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer';import sharp from 'sharp';
await MeshoptEncoder.ready;await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const [i,o,ts]=process.argv.slice(2);const d=await io.read(i);const n=+(ts||1024);
await d.transform(dedup(),prune(),textureCompress({encoder:sharp,targetFormat:'webp',resize:[n,n],quality:+(process.env.Q||88)}),meshopt({encoder:MeshoptEncoder,level:'medium'}));
await io.write(o,d);console.log('ok')
