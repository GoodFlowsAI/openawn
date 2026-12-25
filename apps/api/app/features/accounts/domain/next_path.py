"""Where to send the owner after sign-in: only a path in our own web app, never
another site (an open redirect would let a link send people anywhere)."""


def safe_next(path: str | None) -> str:
    if path and path.startswith("/") and not path.startswith("//") and "\\" not in path:
        return path
    return "/"
