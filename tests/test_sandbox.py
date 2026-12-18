"""The sandbox itself (review: platform.md)."""
import os
import stat


def sockets_under(root: str) -> list:
    """Every Unix socket below root. Only looks at the paths, never connects."""
    found = []
    for folder, _, names in os.walk(root):
        for name in names:
            path = os.path.join(folder, name)
            try:
                if stat.S_ISSOCK(os.lstat(path).st_mode):
                    found.append(path)
            except OSError:
                pass
    return found


# PLAT-8 ---------------------------------------------------------------------------------------------------------------
def test_no_socket_of_the_session_is_reachable():
    # A read-only mount does not stop a connection to a socket: /run (D-Bus, systemd, agents) must not be mounted.
    # /var/run links to /run, and daemons and applications leave sockets below /var as well
    for root in ("/run", "/var/run", "/var"):
        assert sockets_under(root) == [], sockets_under(root)
