"""Reject unavailable loopback ports before spending GPU time on model loading."""
from __future__ import annotations

import argparse
import socket


def check_ports(ports: list[int]) -> None:
    """Check distinct TCP ports on IPv4 loopback without altering existing services.

    Args: ports contains the intended local serving ports. Returns None.
    Raises ValueError for invalid/duplicate ports or OSError for an occupied port.
    This is a preflight, not a reservation; the server must still bind successfully.
    """
    if len(set(ports)) != len(ports) or any(not 1 <= port <= 65535 for port in ports):
        raise ValueError('serving ports must be distinct integers in 1..65535')
    for port in ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(('127.0.0.1', port))
            except OSError as error:
                raise OSError(f'local serving port {port} unavailable; preserve existing service and choose a free port') from error


def main() -> int:
    """Check the supplied ports; print no service contents, credentials or addresses."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ports', type=int, nargs='+')
    args = parser.parse_args()
    try:
        check_ports(args.ports)
    except (ValueError, OSError) as error:
        print(str(error))
        return 2
    print('local serving ports available: ' + ', '.join(map(str, args.ports)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
