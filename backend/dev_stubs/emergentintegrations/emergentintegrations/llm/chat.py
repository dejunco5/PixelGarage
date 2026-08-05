class _Unavailable:
    def __init__(self, *a, **kw):
        raise RuntimeError(
            "emergentintegrations is a local dev stub (the real Emergent SDK "
            "isn't reachable outside the Emergent platform). Set AI_PROVIDER=google "
            "in backend/.env to use the Gemini-key path instead."
        )


class LlmChat(_Unavailable):
    pass


class UserMessage(_Unavailable):
    pass


class ImageContent(_Unavailable):
    pass
