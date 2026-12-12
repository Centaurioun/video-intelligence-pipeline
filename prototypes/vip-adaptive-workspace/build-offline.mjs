// No dependencies, external assets, network or product runtime. Deterministically bundle
// these four owned modules for an offline document. Module server route is separate.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const files=['fixture.mjs','state.mjs','views.mjs','main.mjs'];
const read=name=>readFileSync(new URL(name,import.meta.url),'utf8');
const css=read('styles.css');
const js=files.map(name=>`// ${name}\n`+read(name).replace(/^import[^\n]*\n/gm,'').replace(/^export (?=(const|function|class|let)\b)/gm,'')).join('\n');
if(/<\/script/i.test(js)||/<\/style/i.test(css))throw Error('Unexpected embedded closing tag');
const hash=s=>createHash('sha256').update(s,'utf8').digest('base64');
const policy=`default-src 'none'; script-src 'sha256-${hash(js)}'; style-src 'sha256-${hash(css)}'; img-src 'none'; font-src 'none'; connect-src 'none'; media-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'`;
const html='<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="'+policy+'"><title>VIP - Adaptive Workspace (offline synthetic prototype)</title><style>'+css+'</style></head><body><a href="#workspace" class="skip-link">Skip to workspace</a><div id="app"></div><noscript>JavaScript is needed for this synthetic prototype.</noscript><script type="module">'+js+'</script></body></html>\n';
writeFileSync(new URL('offline.html',import.meta.url),html,'utf8');
console.log('offline.html SHA256 '+createHash('sha256').update(html).digest('hex'));
