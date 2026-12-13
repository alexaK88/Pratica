"""Opt-in proximity search. Approximate coordinates are not stored or cached."""
import math
import os
import threading
import httpx
from backend.core.config import settings
from backend.connect.directory import maps_url

CATEGORIES={'post':'service.post.office','questura':'office.government.migration,service.police','registry':'office.government.public_service,tourism.sights.city_hall','lawyer':'office.lawyer','community':'office.non_profit,office.charity'}
_lock=threading.Lock()
_calls=0

def distance_km(lat,lon,y,x):
    a,b=math.radians(lat),math.radians(y)
    t=math.sin((b-a)/2)**2+math.cos(a)*math.cos(b)*math.sin(math.radians(x-lon)/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,max(0,t))))

def nearby(category,lat,lon):
    global _calls
    key=(os.getenv('GEOAPIFY_API_KEY','') or settings.geoapify_api_key).strip()
    if not key or category not in CATEGORIES:
        return {'status':'unavailable','places':[],'message':'Use external Maps nearby search; in-app proximity requires a configured location API.'}
    # Bound to approximate Italian geographic extent, including islands; not a legal boundary.
    if not (35<=lat<=48 and 6<=lon<=19):return {'status':'unavailable','places':[],'message':'In-app proximity search is limited to the Italian area.'}
    lat,lon=round(lat,3),round(lon,3)
    with _lock:
        if _calls>=40:return {'status':'unavailable','places':[],'message':'Demo proximity search limit reached. Use Maps instead.'}
        _calls+=1
    try:
        with httpx.Client(timeout=6,follow_redirects=False) as client:
            r=client.get('https://api.geoapify.com/v2/places',params={'categories':CATEGORIES[category],'filter':f'circle:{lon},{lat},5000','bias':f'proximity:{lon},{lat}','limit':12,'apiKey':key});r.raise_for_status()
            output=[]
            for feature in r.json().get('features',[])[:12]:
                p=feature['properties'];y,x=float(p['lat']),float(p['lon'])
                if not(math.isfinite(y) and math.isfinite(x) and -90<=y<=90 and -180<=x<=180):continue
                if p.get('country_code') not in (None,'it'):continue
                d=distance_km(lat,lon,y,x)
                if d>5.1:continue
                output.append({'name':str(p.get('name') or p.get('address_line1') or 'Unnamed listing')[:160],'address':str(p.get('formatted') or '')[:400],'distance_km':round(d,2),'directions_url':maps_url(f'{y},{x}',True)})
            output.sort(key=lambda item:item['distance_km'])
        return {'status':'ok','places':output[:3],'message':'Closest returned map candidates by approximate straight-line distance (not travel distance or verified competence). Geoapify / OpenStreetMap contributors.'}
    except (httpx.HTTPError,ValueError,TypeError,KeyError,AttributeError):return {'status':'unavailable','places':[],'message':'Proximity search failed. Use Maps or official directories.'}
