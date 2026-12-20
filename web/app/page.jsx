'use client'
import {useEffect,useRef,useState} from 'react'
export default function Replay(){
 const container=useRef(),[meta,set]=useState({storms:[]}),[id,choose]=useState(''),[show,reveal]=useState(false)
 useEffect(()=>{fetch('/api/storms').then(r=>r.json()).then(d=>{set(d);choose(d.storms[0])})},[])
 useEffect(()=>{
 let map,cancel=false
 if(!id)return
 Promise.all([import('maplibre-gl'),fetch('/api/replay?storm='+encodeURIComponent(id)+'&reveal='+show).then(r=>r.json())]).then(([lib,rows])=>{
 if(cancel)return
 const m=lib.default,bounds=new m.LngLatBounds()
 map=new m.Map({container:container.current,style:{version:8,sources:{},layers:[{id:'bg',type:'background',paint:{'background-color':'#102731'}}]}})
 rows.forEach(x=>{
 const xy=[x.lon,x.lat];bounds.extend(xy)
 new m.Marker({color:show?(x.y?'#ffb866':'#70878b'):'hsl(170 70% '+(25+x.proxy*50)+'%)'}).setLngLat(xy).setPopup(new m.Popup().setText(x.site+' / proxy '+(100*x.proxy).toFixed(1)+'%'+(show?' / '+x.depth.toFixed(1)+' mm':''))).addTo(map)
 })
 map.fitBounds(bounds,{padding:55,maxZoom:15,duration:0})
 })
 return ()=>{cancel=true;map?.remove()}
 },[id,show])
 return <main><h1>SILENCE / {meta.source}</h1><select value={id} onChange={e=>{choose(e.target.value);reveal(false)}}>{meta.storms.map(s=><option key={s}>{s}</option>)}</select> <button onClick={()=>reveal(!show)}>{show?'Hide':'Reveal'} measurements</button><p>{show?'Orange indicates threshold exceedance or equality.':'Brighter green indicates higher proxy probability.'} Select a marker to inspect it.</p><div ref={container} style={{height:'65vh',color:'#102731'}}/></main>
}
