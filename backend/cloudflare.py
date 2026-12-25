"""Optional Cloudflare Tunnel peer validation; never trust arbitrary forwarded headers."""
from ipaddress import ip_address
import os


def client_ip(request):
    peer = request.client.host if request.client else 'unknown'
    trusted = os.environ.get('CF_TUNNEL_PROXY_IP', '')
    if not trusted:
        return peer
    try:
        if ip_address(peer) != ip_address(trusted):
            return peer
        # Only the isolated, explicitly configured cloudflared peer is trusted.
        values = request.headers.getlist('cf-connecting-ip')
        if len(values) == 1:
            return str(ip_address(values[0]))
    except ValueError:
        pass
    return peer
