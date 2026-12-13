"""Optional live places search. Only municipality and category leave the server."""
import os
import threading
import time
import httpx
from backend.core.config import settings
from .directory import maps_url

CATEGORIES = {'post':'service.post.office', 'questura':'office.government.migration,service.police', 'registry':'office.government.public_service,tourism.sights.city_hall', 'lawyer':'office.lawyer', 'community':'office.non_profit,office.charity'}
_lock = threading.Lock()
_cache = {}
_calls = 0


def live_places(city: str, kind: str):
    global _calls
    key = (os.getenv('GEOAPIFY_API_KEY', '') or settings.geoapify_api_key).strip()
    if not key or kind not in CATEGORIES:
        return {'status':'unavailable', 'places':[], 'message':'Use map search and official directories. In-app listings require a configured Geoapify key and supported category.'}
    ck = (city.casefold(), kind)
    with _lock:
        hit = _cache.get(ck)
        if hit and time.monotonic() - hit[0] < 900:
            return hit[1]
        if _calls >= 60:
            return {'status':'unavailable','places':[], 'message':'Live demo search budget reached; use external links.'}
        _calls += 1
    try:
        with httpx.Client(timeout=7, follow_redirects=False) as client:
            response = client.get('https://api.geoapify.com/v1/geocode/search', params={'text':city, 'filter':'countrycode:it', 'type':'city', 'limit':1, 'apiKey':key})
            response.raise_for_status()
            features = response.json().get('features', [])
            if not features:
                return {'status':'unavailable','places':[], 'message':'Municipality not found.'}
            p = features[0]['properties']
            if p.get('country_code') != 'it':
                return {'status':'unavailable','places':[], 'message':'Only Italian municipalities are supported.'}
            lon, lat = float(p['lon']), float(p['lat'])
            response = client.get('https://api.geoapify.com/v2/places', params={'categories':CATEGORIES[kind], 'filter':f'circle:{lon},{lat},5000','bias':f'proximity:{lon},{lat}','limit':12,'apiKey':key})
            response.raise_for_status()
            places = []
            for f in response.json().get('features', [])[:12]:
                p = f['properties']
                name, address = p.get('name') or p.get('address_line1') or 'Unnamed listing', p.get('formatted') or ''
                x,y = float(p['lon']), float(p['lat'])
                if not (-180 <= x <= 180 and -90 <= y <= 90):
                    continue
                places.append({'name':str(name)[:160], 'address':str(address)[:400], 'lat':y,'lon':x,'directions_url':maps_url(f'{y},{x}', True)})
            result = {'status':'ok','places':places,'message':'Mapped candidates, not verified service capability. Data: Geoapify / OpenStreetMap contributors.'}
        with _lock:
            _cache[ck] = (time.monotonic(), result)
        return result
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        # Never echo request URLs containing the API key.
        return {'status':'unavailable','places':[], 'message':'Live search failed. Use the external map or official directory.'}
