"""Runtime patches applied as soon as Python starts."""

import logging

try:
    import rq.utils

    if not hasattr(rq.utils, 'ColorizingStreamHandler'):
        class ColorizingStreamHandler(logging.StreamHandler):
            """Fallback handler used por compatibilidade com rq-scheduler antigo."""

            def emit(self, record):  # pragma: no cover - apenas para compat
                super().emit(record)

        rq.utils.ColorizingStreamHandler = ColorizingStreamHandler
except Exception:
    # Se o RQ ainda não estiver instalado no momento da importação, ignoramos.
    pass
