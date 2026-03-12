import logging

from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from app.services.xiq_client import XIQClient, UnauthorizedError
from app.services.email import EmailService
from app.utils.generate_password import generate_password, generate_username
from app.config import get_config
from app.i18n import templates

logger = logging.getLogger(__name__)
router = APIRouter(prefix='/users')


def _auth_guard(request: Request):
    """Return (token, None) or (None, redirect_response)."""
    token = request.session.get('token')
    if not token:
        return None, RedirectResponse('/login', status_code=303)
    return token, None


def _handle_unauthorized(request: Request):
    request.session.clear()
    return RedirectResponse('/login', status_code=303)


# ── User list ─────────────────────────────────────────────────────────────────

@router.get('/', response_class=HTMLResponse)
def list_users(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    client = XIQClient(token)
    try:
        users = client.list_users()
    except UnauthorizedError:
        return _handle_unauthorized(request)
    return templates.TemplateResponse('users.html', {'request': request, 'users': users})


@router.post('/delete')
def delete(request: Request, user_id: str = Form(...)):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    client = XIQClient(token)
    try:
        client.delete_user(user_id)
    except UnauthorizedError:
        return _handle_unauthorized(request)
    return RedirectResponse('/users', 303)


# ── State 1: Fill in details ──────────────────────────────────────────────────

@router.get('/create', response_class=HTMLResponse)
def create_form(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    request.session.pop('pending_guest', None)
    request.session.pop('last_guest', None)
    client = XIQClient(token)
    try:
        groups = client.list_groups()
    except UnauthorizedError:
        return _handle_unauthorized(request)
    return templates.TemplateResponse(
        'create_user.html', {'request': request, 'groups': groups, 'prefill': None}
    )


@router.get('/create/edit', response_class=HTMLResponse)
def create_edit(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    pending = request.session.get('pending_guest')
    if not pending:
        return RedirectResponse('/users/create', 303)
    client = XIQClient(token)
    try:
        groups = client.list_groups()
    except UnauthorizedError:
        return _handle_unauthorized(request)
    return templates.TemplateResponse(
        'create_user.html', {'request': request, 'groups': groups, 'prefill': pending}
    )


@router.post('/create')
def create_submit(
    request: Request,
    user_group_id: int = Form(...),
    guest_name: str = Form(...),
    email_address: str = Form(""),
    organization: str = Form(""),
    visit_purpose: str = Form(""),
    phone_number: str = Form(""),
    description: str = Form(""),
):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    if not email_address:
        client = XIQClient(token)
        try:
            groups = client.list_groups()
        except UnauthorizedError:
            return _handle_unauthorized(request)
        t = request.state.translations
        return templates.TemplateResponse(
            'create_user.html',
            {
                'request': request,
                'groups': groups,
                'prefill': None,
                'email_error': t.get('error_email_required', 'Email is required.'),
            },
            status_code=422,
        )
    request.session['pending_guest'] = {
        "guest_name": guest_name,
        "email_address": email_address,
        "user_group_id": user_group_id,
        "organization": organization or None,
        "visit_purpose": visit_purpose or None,
        "phone_number": phone_number or None,
        "description": description or None,
    }
    return RedirectResponse('/users/create/confirm', 303)


# ── State 2: Review & confirm ─────────────────────────────────────────────────

@router.get('/create/confirm', response_class=HTMLResponse)
def confirm_form(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    pending = request.session.get('pending_guest')
    if not pending:
        return RedirectResponse('/users/create', 303)

    client = XIQClient(token)
    try:
        groups = client.list_groups()
        group_map = {g['id']: g['name'] for g in groups}
        group_name = group_map.get(pending['user_group_id'],
                                   f"Group #{pending['user_group_id']}")
    except UnauthorizedError:
        return _handle_unauthorized(request)
    except Exception:
        logger.warning("Failed to fetch groups for name resolution")
        group_name = f"Group #{pending['user_group_id']}"

    pending['group_name'] = group_name
    request.session['pending_guest'] = pending

    error = request.session.pop('flash_error', None)
    return templates.TemplateResponse(
        'confirm_user.html', {'request': request, 'guest': pending, 'error': error}
    )


@router.post('/create/confirm')
def confirm_submit(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    pending = request.session.get('pending_guest')
    if not pending:
        return RedirectResponse('/users/create', 303)

    t = request.state.translations
    config = get_config()

    password = generate_password()
    payload = {
        "user_group_id": pending['user_group_id'],
        "user_name": generate_username(pending['email_address']),
        "name": pending['guest_name'] or None,
        "email_address": pending['email_address'],
        "password": password,
    }
    if pending.get('phone_number'):
        payload['phone_number'] = pending['phone_number']
    if pending.get('organization'):
        payload['organization'] = pending['organization']
    if pending.get('visit_purpose'):
        payload['visit_purpose'] = pending['visit_purpose']
    if pending.get('description'):
        payload['description'] = pending['description']

    client = XIQClient(token)
    try:
        user = client.create_user(payload)
    except UnauthorizedError:
        return _handle_unauthorized(request)

    if not user:
        request.session['flash_error'] = t.get('error_generic', 'An error occurred.')
        return RedirectResponse('/users/create/confirm', 303)

    try:
        EmailService.send_guest_credentials(
            guest_name=pending['guest_name'],
            email_address=pending['email_address'],
            password=password,
            config=config,
            strings=t,
        )
    except Exception:
        logger.exception("Email delivery failed after XIQ user creation")
        request.session['flash_error'] = t.get('error_email_send', 'Email could not be sent.')
        request.session['last_guest'] = {
            "guest_name": pending['guest_name'],
            "email_address": pending['email_address'],
            "group_name": pending.get('group_name', ''),
        }
        request.session.pop('pending_guest', None)
        return RedirectResponse('/users/create/success', 303)

    request.session['last_guest'] = {
        "guest_name": pending['guest_name'],
        "email_address": pending['email_address'],
        "group_name": pending.get('group_name', ''),
    }
    request.session.pop('pending_guest', None)
    return RedirectResponse('/users/create/success', 303)


# ── State 3: Success ──────────────────────────────────────────────────────────

@router.get('/create/success', response_class=HTMLResponse)
def create_success(request: Request):
    token, redir = _auth_guard(request)
    if redir:
        return redir
    last_guest = request.session.get('last_guest')
    if not last_guest:
        return RedirectResponse('/users/create', 303)
    error = request.session.pop('flash_error', None)
    return templates.TemplateResponse(
        'success_user.html', {'request': request, 'last_guest': last_guest, 'error': error}
    )
