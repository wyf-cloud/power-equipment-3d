const path = require('node:path');
const [mods,entry] = process.argv.slice(2);
require(path.join(mods,'esbuild')).build({entryPoints:[entry],nodePaths:[mods],bundle:true,minify:true,write:false,target:'es2022',legalComments:'inline',format:'iife'}).then(r=>process.stdout.write(r.outputFiles[0].text)).catch(()=>process.exitCode=1);
