"""Fail before preparation/admission if the execution context cannot resolve DNS."""
import socket

HOSTS = ('generativelanguage.googleapis.com', 'api.minimax.io', 'openrouter.ai')


def network_ready_prepare(prepare, now, resolver=None):
    resolve = socket.getaddrinfo if resolver is None else resolver
    for host in HOSTS:
        if not resolve(host, 443, type=socket.SOCK_STREAM):
            raise RuntimeError('No DNS result for ' + host)
    evidence = {'dns_preflight_passed': True, 'hostnames': list(HOSTS),
                'provider_requests': 0, 'inference_availability_not_established': True}
    return prepare(now), evidence
