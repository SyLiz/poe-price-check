"""Shared transport. Never follow redirects from API or icon hosts."""

import urllib.request


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """ไม่ตาม redirect — กันถูกพาไป host อื่นนอกจากที่อนุญาต."""

    def redirect_request(self, *args, **kwargs):
        return None


opener = urllib.request.build_opener(_NoRedirect)


def read_limited(response, limit: int = 8 * 1024 * 1024) -> bytes:
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("response exceeds size limit")
    return data
