import base64
import binascii
import secrets
from collections import defaultdict
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from backend.core.config import settings
from backend.core.session_context import current_owner


def install_demo_protection(app: FastAPI) -> None:
    if not settings.demo_mode:
        return
    if len(settings.demo_session_secret) < 32:
        raise RuntimeError('A strong DEMO_SESSION_SECRET is required.')
    if not 0 < settings.demo_session_ai_budget <= settings.demo_ai_budget:
        raise RuntimeError('Invalid demo inference budgets.')
    usage, writes = defaultdict(int), defaultdict(int)
    total_usage = total_writes = 0

    def reject(status, detail, headers=None):
        return JSONResponse(status_code=status, content={'detail':detail},
                            headers={'Cache-Control':'no-store', **(headers or {})})

    @app.middleware('http')
    async def guard(request: Request, call_next):
        nonlocal total_usage, total_writes
        path = request.url.path.rstrip('/')
        if path == '/api/health' and request.method in ('GET','HEAD'):
            return await call_next(request)
        if settings.demo_password:
            scheme, _, credentials = request.headers.get('Authorization','').partition(' ')
            valid = False
            if scheme.lower() == 'basic':
                try:
                    valid = secrets.compare_digest(base64.b64decode(credentials, validate=True),
                                                   f'judge:{settings.demo_password}'.encode())
                except (ValueError, binascii.Error):
                    pass
            if not valid:
                return reject(401,'Demo access required.',{'WWW-Authenticate':'Basic realm="Pratica Demo"'})
        uid = request.session.get('owner_id')
        if not isinstance(uid,str) or len(uid) < 32:
            uid = secrets.token_urlsafe(32)
            request.session['owner_id'] = uid
        write = path.startswith('/api/') and request.method in {'POST','PATCH','PUT','DELETE'}
        discovery = ((path.startswith('/api/knowledge/') and path.endswith('/discover'))
                     or path == '/api/connect/places')
        if write:
            content_length = request.headers.get('Content-Length')
            if content_length and (not content_length.isdecimal() or int(content_length) > 6 * 1024 * 1024):
                return reject(413,'Request exceeds demo upload limit.')
            origin = request.headers.get('Origin')
            if origin and urlsplit(origin).netloc.casefold() != request.headers.get('host','').casefold():
                return reject(403,'Cross-origin write rejected.')
        if write or discovery:
            if total_writes >= 500 or writes[uid] >= 60:
                return reject(429,'Demo request limit reached.')
            total_writes += 1
            writes[uid] += 1
        cost = 0
        if request.method == 'POST' and (path == '/api/navigator/inbox/inspect' or (path.startswith('/api/autopilot/') and path.endswith('/inspect'))):
            cost = 1
        if request.method == 'POST' and path.startswith('/api/navigator/workspaces/') and path.endswith('/learn'):
            cost = 1
        if request.method == 'POST' and path.startswith('/api/cases/'):
            operation = path.rsplit('/',1)[-1]
            cost = 2 if operation == 'analyze' else int(operation in {'refine','documents','correspondence'})
        if cost:
            if total_usage+cost > settings.demo_ai_budget or usage[uid]+cost > settings.demo_session_ai_budget:
                return reject(429,'Demo AI usage limit reached.')
            total_usage += cost
            usage[uid] += cost
        token = current_owner.set(uid)
        try:
            response = await call_next(request)
            if path.startswith('/api/') or path.startswith('/connect') or path in ('','/cases'):
                response.headers['Cache-Control'] = 'no-store'
            return response
        finally:
            current_owner.reset(token)

    app.add_middleware(SessionMiddleware, secret_key=settings.demo_session_secret,
                       session_cookie='pratica_session', same_site='lax',
                       https_only=settings.demo_secure_cookie, max_age=86400)
