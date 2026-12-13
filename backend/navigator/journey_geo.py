"""Bounded, opt-in geocoding of user-selected public service addresses.
The user's own coordinates never reach this endpoint. No geocoding cache/storage.
"""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import os
import math
import httpx
from backend.core.config import settings

_lock=Lock()
_calls=0


def geocode_addresses(addresses):
    global _calls
    key=(os.getenv('GEOAPIFY_API_KEY','') or settings.geoapify_api_key).strip()
    unique=list(dict.fromkeys(addresses))
    if not key:return {'locations':{},'message':'Geographic optimization needs a Geoapify key. Preparation order remains available.'}
    with _lock:
        if _calls+len(unique)>60:return {'locations':{},'message':'Demo geocoding limit reached. Use preparation order.'}
        _calls+=len(unique)
    def lookup(address):
        try:
            with httpx.Client(timeout=5,follow_redirects=False) as client:
                r=client.get('https://api.geoapify.com/v1/geocode/search',params={'text':address,'filter':'countrycode:it','limit':1,'apiKey':key});r.raise_for_status()
                f=r.json().get('features',[])
                if not f:return None
                p=f[0]['properties'];lat,lon=float(p['lat']),float(p['lon'])
                if p.get('country_code')!='it' or p.get('result_type') not in ('amenity','building') or float(p.get('rank',{}).get('confidence',0))<0.8:return None
                if not(math.isfinite(lat) and math.isfinite(lon) and 35<=lat<=48 and 6<=lon<=19):return None
                return {'lat':lat,'lon':lon}
        except (httpx.HTTPError,ValueError,TypeError,KeyError,AttributeError):return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        locations={a:v for a,v in zip(unique,pool.map(lookup,unique)) if v is not None}
    return {'locations':locations,'message':'Approximate coordinates from Geoapify / OpenStreetMap contributors. '+('Some addresses could not be confidently located; preparation order is retained.' if len(locations)<len(unique) else 'Use official addresses to confirm the actual destination.')}
