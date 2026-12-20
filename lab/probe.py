"""Read-only provider check. No raw personal records saved or printed."""
from concurrent.futures import ThreadPoolExecutor
import urllib.request,json
from .data import IDS, validate_payload

def check(pair):
    name,i=pair
    url=f'https://data.cityofnewyork.us/api/views/{i}'
    try:
        with urllib.request.urlopen(url,timeout=25) as r:
            info=json.loads(validate_payload(r.read()))
        if info.get('id')!=i or not info.get('columns'): raise ValueError('Missing schema')
        return name,'SCHEMA ONLY',len(info['columns'])
    except Exception as e:
        return name,'BLOCKED',str(e)

if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(check,IDS.items()))
    for row in results: print(*row)
    print('No uptime, negative labels or accuracy verified.')
    if any(x[1]=='BLOCKED' for x in results): raise SystemExit(1)
