"""Export synthetic replay only; never bundle research data."""
import json
from pathlib import Path
from .paths import report_dir
def main():
    rows=json.loads((report_dir('SYNTHETIC','storm')/'replay.json').read_text())
    if not rows or any(r['source']!='SYNTHETIC' for r in rows): raise ValueError('Synthetic only')
    source=Path('web/index.html').read_text(encoding='utf8')
    a=source.index('async function get')
    b=source.index('async function load')
    data=json.dumps(rows,separators=(',',':')).replace('<',r'\u003c')
    loader="""async function get(path){
    if(path==='/api/storms')return {source:'SYNTHETIC',storms:[...new Set(offline.map(r=>r.storm))].sort()};
    const q=new URL(path,'https://offline.invalid').searchParams;
    return offline.filter(x=>x.storm===q.get('storm')).map(x=>{let r={...x};if(q.get('reveal')!=='true'){delete r.y;delete r.depth}return r})
    }
    """
    Path('Open-Replay.html').write_text(source[:a]+'const offline='+data+';\n'+loader+source[b:],encoding='utf8')
if __name__=='__main__': main()
