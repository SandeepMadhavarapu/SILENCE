"""Local historical replay with an explicit reveal step."""
import json,os
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse

app=FastAPI(title='SILENCE | research replay')
from .paths import report_dir
root=report_dir('DEVELOPMENT' if os.getenv('SILENCE_REVIEW')=='1' else 'SYNTHETIC','storm')
def rows():
    f=root/'replay.json'
    if not f.exists(): raise HTTPException(404,'Run the development workflow first')
    return json.loads(f.read_text())

@app.get('/')
def home(): return FileResponse('web/index.html')

@app.get('/api/storms')
def storms():
    data=rows()
    return {'source':data[0]['source'],'storms':sorted(set(x['storm'] for x in data))}

@app.get('/api/replay')
def replay(storm:str,reveal:bool=False):
    allowed=['site','lat','lon','rain','reports','other','expected','environment','proxy','start']
    if reveal: allowed+=['depth','y']
    data=[{k:r[k] for k in allowed} for r in rows() if r['storm']==storm]
    if not data: raise HTTPException(404,'Unknown storm')
    return data
