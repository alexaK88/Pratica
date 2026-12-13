from contextvars import ContextVar

current_owner: ContextVar[str] = ContextVar('current_owner', default='local')
