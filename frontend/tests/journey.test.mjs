import {test} from 'node:test';
import assert from 'node:assert/strict';
import {optimizeStops,routeUrl} from '../src/components/navigator/journeyMath.ts';
const origin={lat:45,lon:9};
const item=(id,lat,lon,after=[])=>({stop:{id,after},place:{name:id,address:`${id}, Pavia, Italia`,lat,lon}});
test('shortest straight-line order among chosen stops',()=>{
 const near=item('near',45.01,9),far=item('far',45.03,9),mid=item('mid',45.02,9);
 const result=optimizeStops([far,near,mid],origin);
 assert.deepEqual(result.stops.map(x=>x.stop.id),['near','mid','far']);assert.ok(result.distanceKm>3&&result.distanceKm<4);
});
test('preparation dependencies override distance and input order',()=>{
 const submit=item('submit',45.001,9,['print','stamp']),print=item('print',45.04,9),stamp=item('stamp',45.02,9);
 assert.equal(optimizeStops([submit,print,stamp],origin).stops.at(-1).stop.id,'submit');
 const fallback=optimizeStops([submit,print,stamp],null);
 assert.equal(fallback.stops.at(-1).stop.id,'submit');assert.equal(fallback.distanceKm,null);
});
test('unknown coordinates and cycles fail safely',()=>{
 const a=item('a',45.01,9),b=item('b',45.02,9);delete b.place.lat;
 assert.equal(optimizeStops([a,b],origin).distanceKm,null);
 a.stop.after=['b'];b.stop.after=['a'];assert.throws(()=>optimizeStops([a,b],origin),/dependencies/);
});
test('mobile map link preserves chosen stop order without sharing origin',()=>{
 const a=item('copyshop',45.01,9),b=item('post',45.02,9,['copyshop']);
 const url=new URL(routeUrl([a,b],'walking'));
 assert.equal(url.host,'www.google.com');assert.equal(url.searchParams.get('destination'),b.place.address);assert.equal(url.searchParams.get('waypoints'),a.place.address);assert.equal(url.searchParams.get('origin'),null);
});
