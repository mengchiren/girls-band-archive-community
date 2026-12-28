import {build} from 'vite'
import vue from '@vitejs/plugin-vue'
import {mkdir,writeFile,readFile} from 'node:fs/promises'
const result=await build({
 root:'src',base:'./',plugins:[vue()],configFile:false,
 build:{write:false,cssCodeSplit:false,modulePreload:false,reportCompressedSize:false,
 rollupOptions:{input:'src/main.js',output:{format:'iife',inlineDynamicImports:true}}}
})
const js=result.output.find(x=>x.type==='chunk').code
const css=result.output.find(x=>x.fileName.endsWith('.css')).source
const raw=await readFile('src/index.html','utf8')
const notices=await Promise.all(['LICENSE','THIRD_PARTY_LICENSES.txt'].map(f=>readFile(f,'utf8')))
const html=raw.replace('</head>',()=> '<!--\n'+notices.join('\n').replaceAll('--','—')+'\n--></head>').replace('<script type="module" src="./main.js"></script>',()=>'<style>'+css+'</style><script>'+js.replace(/<\/script/gi,'<\\/script')+'</script>')
await mkdir('docs',{recursive:true})
await writeFile('docs/index.html',html)
await writeFile('docs/.nojekyll','')
console.log('docs/index.html',Buffer.byteLength(html),'bytes')
