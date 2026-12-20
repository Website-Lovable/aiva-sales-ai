import asyncio
import json
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from .config import Settings
from .db import database, Task, Audit, LoginSession, LoginAttempt, log, now
from .security import verify, digest
from .agents_team import Team, ROLES

STATIC = Path(__file__).parent / 'static'


class Login(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=200)


class NewTask(BaseModel):
    # Mọi liên hệ khách hàng luôn vào qua AI-01 (điều phối) trước — Pha 1 chưa cho giao thẳng chuyên gia.
    owner: Literal['AI-01'] = 'AI-01'
    title: str = Field(min_length=3, max_length=200)
    brief: str = Field(min_length=5, max_length=8000)
    consent: bool = False
    budget: float = Field(default=2, ge=0.1, le=20, allow_inf_nan=False)


class Decision(BaseModel):
    action: Literal['approve', 'rework']
    note: str = Field(default='', max_length=2000)


def task_json(task):
    result = {c.name: getattr(task, c.name) for c in Task.__table__.columns}
    result['usage'] = json.loads(result['usage'])
    result['code'] = 'SALES-' + task.id[:8].upper()
    return result


def create_app(settings=None):
    cfg = settings or Settings()
    if cfg.mode not in ('mock', 'live'):
        raise RuntimeError('AI_MODE phải là mock hoặc live')
    if not cfg.password_hash:
        raise RuntimeError('Chưa cấu hình ADMIN_PASSWORD_HASH. Chạy python -m scripts.setup_admin')
    engine, sessions = database(cfg.database_url)
    queue = asyncio.Queue()

    async def worker():
        while True:
            task_id = await queue.get()
            try:
                await Team(cfg, sessions, task_id).execute()
            finally:
                queue.task_done()

    @asynccontextmanager
    async def lifespan(app):
        with sessions() as db:
            for task in db.scalars(select(Task).where(Task.status == 'running')).all():
                task.status = 'failed'
                task.result = 'Máy chủ khởi động lại trong khi xử lý. Không tự thử lại để tránh tính phí trùng.'
                log(db, 'system', 'interrupted', task.id)
            db.commit()
            ids = db.scalars(select(Task.id).where(Task.status == 'queued', Task.parent_id.is_(None)).order_by(Task.created_at)).all()
        for task_id in ids:
            queue.put_nowait(task_id)
        job = asyncio.create_task(worker())
        yield
        job.cancel()
        try:
            await job
        except asyncio.CancelledError:
            pass
        engine.dispose()

    app = FastAPI(title='AIVA SALES AI', lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.sessions, app.state.settings, app.state.queue = sessions, cfg, queue

    @app.middleware('http')
    async def security_headers(request, call_next):
        if request.headers.get('content-length', '').isdigit() and int(request.headers['content-length']) > 1100000:
            return JSONResponse({'detail': 'Nội dung quá lớn'}, 413)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        if cfg.secure_cookie:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        return response

    def require_admin(request: Request):
        token = request.cookies.get('aiva_session', '')
        with sessions() as db:
            session = db.get(LoginSession, digest(token))
            if not session or session.expires < time.time():
                raise HTTPException(401, 'Vui lòng đăng nhập')
            if request.method not in ('GET', 'HEAD') and not secrets.compare_digest(request.headers.get('x-csrf-token', ''), session.csrf):
                raise HTTPException(403, 'CSRF không hợp lệ')
            return session

    @app.get('/health')
    def health():
        with engine.connect() as connection:
            from sqlalchemy import text
            connection.execute(text('SELECT 1'))
        return {'status': 'ok'}

    @app.get('/')
    def index():
        return FileResponse(STATIC / 'index.html')

    @app.post('/api/login')
    def login(data: Login, request: Request):
        origin = request.headers.get('origin')
        if origin and origin.rstrip('/') != str(request.base_url).rstrip('/'):
            raise HTTPException(403, 'Nguồn đăng nhập không hợp lệ')
        with sessions() as db:
            cutoff = time.time() - 900
            db.execute(delete(LoginAttempt).where(LoginAttempt.at < cutoff))
            attempts = db.scalars(select(LoginAttempt)).all()
            if len(attempts) >= 10:
                raise HTTPException(429, 'Đăng nhập quá nhiều lần. Thử lại sau 15 phút.')
            db.add(LoginAttempt(at=time.time()))
            valid = verify(data.password, cfg.password_hash) and secrets.compare_digest(data.username, cfg.admin_user)
            if not valid:
                log(db, 'anonymous', 'login_failed')
                db.commit()
                raise HTTPException(401, 'Thông tin đăng nhập không đúng')
            token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            db.execute(delete(LoginSession).where(LoginSession.expires < time.time()))
            db.add(LoginSession(digest=digest(token), csrf=csrf, expires=time.time() + 28800))
            log(db, 'admin', 'login')
            db.commit()
        response = JSONResponse({'csrf': csrf})
        response.set_cookie('aiva_session', token, httponly=True, secure=cfg.secure_cookie, samesite='strict', max_age=28800)
        return response

    @app.get('/api/me')
    def me(session=Depends(require_admin)):
        return {'username': cfg.admin_user, 'csrf': session.csrf, 'mode': cfg.mode, 'roles': ROLES, 'model': cfg.model,
                'limits': {'max_calls': cfg.max_calls, 'max_delegations': cfg.max_delegations, 'timeout_seconds': cfg.timeout}}

    @app.post('/api/logout')
    def logout(session=Depends(require_admin)):
        with sessions() as db:
            db.execute(delete(LoginSession).where(LoginSession.digest == session.digest))
            log(db, 'admin', 'logout')
            db.commit()
        response = JSONResponse({'ok': True})
        response.delete_cookie('aiva_session')
        return response

    @app.get('/api/tasks')
    def tasks(_=Depends(require_admin)):
        with sessions() as db:
            rows = db.scalars(select(Task).order_by(Task.created_at.desc()).limit(200)).all()
            return [task_json(t) for t in rows]

    def insert_task(data, db):
        if cfg.mode == 'live' and not data.consent:
            raise HTTPException(400, 'Cần cho phép OpenAI xử lý brief')
        task = Task(owner=data.owner, title=data.title, brief=data.brief, mode=cfg.mode,
                    consent=int(data.consent), budget=data.budget)
        db.add(task)
        db.flush()
        log(db, 'admin', 'created', task.id, f'{cfg.mode}; OpenAI consent={data.consent}')
        return task

    @app.post('/api/tasks', status_code=201)
    async def create_task(data: NewTask, _=Depends(require_admin)):
        with sessions() as db:
            task = insert_task(data, db)
            db.commit()
        queue.put_nowait(task.id)
        return task_json(task)

    @app.get('/api/tasks/{task_id}')
    def task_detail(task_id: str, _=Depends(require_admin)):
        with sessions() as db:
            task = db.get(Task, task_id)
            if not task:
                raise HTTPException(404, 'Không tìm thấy công việc')
            result = task_json(task)
            result['children'] = [task_json(t) for t in db.scalars(select(Task).where(Task.parent_id == task_id).order_by(Task.created_at)).all()]
            result['history'] = [{c.name: getattr(a, c.name) for c in Audit.__table__.columns} for a in db.scalars(select(Audit).where(Audit.task_id == task_id).order_by(Audit.id)).all()]
            return result

    @app.post('/api/tasks/{task_id}/decision')
    async def decide(task_id: str, data: Decision, _=Depends(require_admin)):
        with sessions() as db:
            task = db.get(Task, task_id)
            if not task:
                raise HTTPException(404, 'Không tìm thấy công việc')
            if task.parent_id:
                raise HTTPException(409, 'Phê duyệt thông qua công việc mẹ')
            if data.action == 'approve':
                if task.status != 'awaiting_approval':
                    raise HTTPException(409, 'Chỉ duyệt kết quả đang chờ duyệt')
                task.status, task.updated_at = 'approved', now()
                log(db, 'admin', 'approved_internal_draft', task.id, data.note)
                db.commit()
                return task_json(task)
            if task.status not in ('awaiting_approval', 'failed', 'approved') or not data.note.strip():
                raise HTTPException(409, 'Cần kết quả đã xử lý và lý do làm lại')
            if len(task.brief + data.note) > 7500:
                raise HTTPException(400, 'Brief quá dài; tạo công việc mới rút gọn')
            new = insert_task(NewTask(owner='AI-01', title=task.title, brief=task.brief + '\nYêu cầu làm lại: ' + data.note,
                                      consent=bool(task.consent), budget=task.budget), db)
            log(db, 'admin', 'rework_requested', task.id, f'{new.id}: {data.note}')
            db.commit()
        queue.put_nowait(new.id)
        return task_json(new)

    app.mount('/static', StaticFiles(directory=STATIC), name='static')
    return app
