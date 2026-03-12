import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from fastapi.responses import HTMLResponse, RedirectResponse
from app.routes import auth, users, smtp_test, groups, locale
from app.i18n import LocalizationMiddleware, templates
from app.config import get_config

BASE = os.path.dirname(os.path.abspath(__file__))
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.environ.get("SECRET_KEY", "change-me-in-production"))
app.add_middleware(LocalizationMiddleware)

app.mount('/static', StaticFiles(directory=os.path.join(BASE, 'static')), name='static')
app.include_router(auth.router)
app.include_router(groups.router)
app.include_router(users.router)
app.include_router(smtp_test.router)
app.include_router(locale.router)

# Make CustomerConfig available in all templates without passing it per-route.
templates.env.globals["config"] = get_config()


@app.get('/', response_class=HTMLResponse)
def dash(request: Request):
    """Redirect unauthenticated users to login before showing the dashboard."""
    if not request.session.get('token'):
        return RedirectResponse('/login')
    return templates.TemplateResponse('dashboard.html', {'request': request})
