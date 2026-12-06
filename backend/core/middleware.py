import threading

_state = threading.local()


def get_current_user():
    return getattr(_state, "user", None)


def set_current_user(user):
    _state.user = user


class CurrentUserMiddleware:
    """Stores the request user in thread-local state so audit signals can read it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _state.user = request.user if request.user.is_authenticated else None
        try:
            return self.get_response(request)
        finally:
            _state.user = None
