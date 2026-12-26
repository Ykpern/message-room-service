"""Replay room memberships, posts and incremental history reads with a structured rejection log and per-room sequence tracking."""
from room_store import Rooms

def base_run(data):
    api = Rooms()
    posts = []
    reads = []
    rejected = []
    for i, e in enumerate(data['events']):
        try:
            if e['type'] == 'join':
                api.join(e['room'], e['user'])
            elif e['type'] == 'post':
                posts.append({'event': i, 'id': api.post(e['room'], e['user'], e['body'])})
            elif e['type'] == 'read':
                reads.append({'room': e['room'], 'messages': [{'id': id, 'user': u, 'body': b} for id, u, b in api.history(e['room'], e.get('after', 0))]})
            else:
                raise ValueError('Unknown event')
        except PermissionError as exc:
            rejected.append({'event': i, 'reason': str(exc)})
    return {'posts': posts, 'reads': reads, 'rejected': rejected, 'room_counts': {room: len(api.history(room)) for room in data['rooms']}}


from cursor_delivery import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
