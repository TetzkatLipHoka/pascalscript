"""The kinds of table entries, see TestCases/tools/gen_mega.py."""


class Test:
    def __init__(self, kind, name, body='', decl='', src=None, want='?', guard=None, known=None):
        self.kind = kind
        self.name = name
        self.body = body
        self.decl = decl
        self.src = src
        self.want = want
        self.guard = guard
        self.known = known


def reset_ids():
    pass


def N(name, body, decl='', guard=None, known=None):
    return Test('N', name, body, decl, guard=guard, known=known)


def A(name, body, decl='', guard=None, known=None):
    return Test('A', name, body, decl, guard=guard, known=known)


def S(name, body, decl='', want='?', guard=None, known=None):
    return Test('S', name, body, decl, want=want, guard=guard, known=known)


def E(name, src, want='?', guard=None, known=None):
    return Test('E', name, src=src, want=want, guard=guard, known=known)


def H(name, src, want='?', guard=None, known=None):
    return Test('H', name, src=src, want=want, guard=guard, known=known)
