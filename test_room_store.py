from room_store import Rooms
r = Rooms()
r.join('a', 'x')
i = r.post('a', 'x', 'hello')
assert r.history('a') == [(i, 'x', 'hello')] and r.history('a', i) == []
try:
    r.post('a', 'y', 'no')
except PermissionError:
    pass
else:
    raise AssertionError('Unauthorized post')
print('Room tests passed')
