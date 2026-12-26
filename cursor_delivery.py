"""Membership-scoped message delivery and cursor-based pagination."""

from collections import defaultdict

class RoomJournal:
    def __init__(self,rooms):
        self.members={name:set() for name in rooms}
        self.messages=defaultdict(list)
    def join(self,room,user): self.members[room].add(user)
    def post(self,room,user,body):
        if user not in self.members[room]: return False
        self.messages[room].append({"seq":len(self.messages[room])+1,"user":user,"body":body})
        return True
    def page(self,room,after,limit=50):
        if after<0 or limit<1: raise ValueError("Invalid cursor")
        values=[row for row in self.messages[room] if row["seq"]>after][:limit]
        return {"messages":values,"next_cursor":values[-1]["seq"] if values else after}

def analyze(data):
    journal=RoomJournal(data["rooms"]); denied=0; pages=[]
    for e in data["events"]:
        if e["type"]=="join": journal.join(e["room"],e["user"])
        elif e["type"]=="post": denied+=not journal.post(e["room"],e["user"],e["body"])
        elif e["type"]=="read": pages.append(journal.page(e["room"],e["after"]))
    return {"denied":denied,"pages":pages,"room_sizes":{k:len(v) for k,v in journal.messages.items()}}
