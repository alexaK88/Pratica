import type {JourneyStop,Place} from '../../types/navigator';
export type Coordinates={lat:number;lon:number};
export type ChosenStop={stop:JourneyStop;place:Place};
export function hasCoordinates(p:Place):p is Place & Coordinates {
 return typeof p.lat==='number'&&typeof p.lon==='number'&&Number.isFinite(p.lat)&&Number.isFinite(p.lon)&&Math.abs(p.lat)<=90&&Math.abs(p.lon)<=180;
}
function distance(a:Coordinates,b:Coordinates){const rad=Math.PI/180;const dlat=(b.lat-a.lat)*rad,dlon=(b.lon-a.lon)*rad;const h=Math.sin(dlat/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin(dlon/2)**2;return 12742*Math.asin(Math.sqrt(Math.max(0,Math.min(1,h))));}
// Exact enumeration is deliberately limited to four stops (mobile Maps limit).
// Never let an optional visit override the order of its administrative prerequisites.
export function optimizeStops(items:ChosenStop[],origin:Coordinates|null){
 if(items.length>4)throw Error('Plan up to four visits at a time.');
 const canRank=!!origin&&items.every(x=>hasCoordinates(x.place));
 let best:ChosenStop[]|null=null,bestCost=Infinity;
 const ids=new Set(items.map(x=>x.stop.id));
 function visit(order:ChosenStop[],rest:ChosenStop[],cost:number){
  if(!rest.length){if(cost<bestCost){bestCost=cost;best=order}return;}
  for(const item of rest){if(item.stop.after.some(id=>ids.has(id)&&!order.some(o=>o.stop.id===id)))continue;
   const last=order.length?order[order.length-1].place:origin;
   const delta=canRank&&last?distance(last as Coordinates,item.place as Coordinates):0;
   visit([...order,item],rest.filter(x=>x!==item),cost+delta);
  }
 }
 visit([],items,0);
 if(!best)throw Error('The selected visits have incompatible dependencies.');
 return {stops:best as ChosenStop[],distanceKm:canRank?bestCost:null};
}
export function routeUrl(stops:ChosenStop[],mode:'walking'|'driving'|'transit'){
 if(!stops.length||stops.length>4)return '';
 const destinations=stops.map(({place:p})=>p.address || (hasCoordinates(p)?`${p.lat},${p.lon}`:p.name));
 // Omit origin: the map application can use the current location if permitted.
 const params=new URLSearchParams({api:'1',destination:destinations[destinations.length-1],travelmode:mode});
 if(destinations.length>1)params.set('waypoints',destinations.slice(0,-1).join('|'));
 return `https://www.google.com/maps/dir/?${params}`;
}
