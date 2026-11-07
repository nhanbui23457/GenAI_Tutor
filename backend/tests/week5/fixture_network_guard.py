"""Fixture-only network boundary, including Windows asyncio socket pairs."""
import weakref


def owned_loopback_guard(database_port):
    listeners=weakref.WeakSet()
    def guard(event,args):
        if event=='socket.bind':
            address=args[1]
            if address[0] not in ('127.0.0.1','::1'):
                raise RuntimeError('Fixture listener must use loopback')
            listeners.add(args[0])
        elif event=='socket.connect':
            address=args[1]
            allowed=address==('127.0.0.1',database_port)
            # asyncio creates a socket pair by binding a private local listener.
            # It may connect only while that exact process-owned listener exists.
            for listener in list(listeners):
                try: allowed=allowed or address==listener.getsockname()
                except OSError: pass
            if not allowed:
                raise RuntimeError('Only owned fixture sockets are permitted')
        elif event=='socket.getaddrinfo' and args[0] not in ('127.0.0.1','::1',None):
            raise RuntimeError('External host resolution forbidden')
    return guard
