"""Offline-tested per-instance observer, not yet installed in the live operator.

Do not replace http.client.HTTPSConnection itself: Python 3.9's constructor
resolves that module global in super(HTTPSConnection, self). This helper attaches
observation to an already constructed standard connection instead. It creates
no connection, reads no credential, sends nothing, and grants no authority.
"""
import http.client
from types import MethodType

from .budget import require

STANDARD_HTTPS = http.client.HTTPSConnection


def attach(connection, host, port, timeout, capture):
    require(http.client.HTTPSConnection is STANDARD_HTTPS and type(connection) is STANDARD_HTTPS,
            'Unmodified standard HTTPS connection required')
    require(connection.host == host and connection.port == port and connection.timeout == timeout and
            connection.sock is None and connection._tunnel_host is None,
            'Expected unopened direct connection required')
    require('request' not in connection.__dict__ and not hasattr(connection, 'observed_route') and callable(capture),
            'One observation attachment only')
    connection.observed_route = [{'host':host,'port':port,'timeout':timeout}]

    def observed(self, method, url, body=None, headers=None, *, encode_chunked=False):
        require(not encode_chunked, 'Unexpected transport encoding')
        return capture(self, method, url, body, headers)

    connection.request = MethodType(observed, connection)
    return connection
