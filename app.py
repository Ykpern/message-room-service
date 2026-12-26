import sqlite3

class Rooms:

    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('CREATE TABLE members(room TEXT,user TEXT,PRIMARY KEY(room,user));CREATE TABLE messages(id INTEGER PRIMARY KEY,room TEXT,user TEXT,body TEXT)')

    def join(self, room, user):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO members VALUES(?,?)', (room, user))

    def post(self, room, user, body):
        if not self.db.execute('SELECT 1 FROM members WHERE room=? AND user=?', (room, user)).fetchone():
            raise PermissionError('Join required')
        with self.db:
            return self.db.execute('INSERT INTO messages(room,user,body) VALUES(?,?,?)', (room, user, body)).lastrowid

    def history(self, room, after=0):
        return self.db.execute('SELECT id,user,body FROM messages WHERE room=? AND id>? ORDER BY id', (room, after)).fetchall()
if __name__ == '__main__':
    r = Rooms()
    r.join('dev', 'demo')
    r.post('dev', 'demo', 'Hello')
    print(r.history('dev'))
