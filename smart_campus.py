#!/usr/bin/env python3
"""
Smart Campus Resource Allocation System
Python 3.10+ | Standard Library Only
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional
import heapq
import json
from collections import deque
import itertools
import sys


@dataclass
class User:
    user_id: int
    name: str
    role: str  # "student" or "faculty"

    @property
    def priority(self) -> int:
        return 0 if self.role == "faculty" else 1


@dataclass
class Resource:
    resource_id: int
    name: str


@dataclass
class Booking:
    booking_id: int
    user_id: int
    resource_id: int
    start: datetime
    end: datetime


@dataclass(order=True)
class BookingRequest:
    sort_key: tuple
    request_id: int
    user_id: int
    resource_id: int
    start: datetime
    end: datetime




class SmartCampusSystem:
    def __init__(self):
        self.users: Dict[int, User] = {}
        self.resources: Dict[int, Resource] = {}
        self.allocations: Dict[int, List[Booking]] = {}
        self.waitlist: Dict[int, deque] = {}

        self._user_counter = itertools.count(1)
        self._resource_counter = itertools.count(1)
        self._booking_counter = itertools.count(1)
        self._request_counter = itertools.count(1)

    

    @staticmethod
    def parse_time(ts: str) -> datetime:
        return datetime.fromisoformat(ts)

    @staticmethod
    def overlaps(a_start, a_end, b_start, b_end) -> bool:
        return not (a_end <= b_start or b_end <= a_start)

    

    def add_user(self, name: str, role: str):
        uid = next(self._user_counter)
        self.users[uid] = User(uid, name, role)
        print(f"User added: {uid} - {name} ({role})")

    def add_resource(self, name: str):
        rid = next(self._resource_counter)
        self.resources[rid] = Resource(rid, name)
        self.allocations[rid] = []
        self.waitlist[rid] = deque()
        print(f"Resource added: {rid} - {name}")

    

    def request_booking(self, user_id: int, resource_id: int,
                        start: str, end: str):

        user = self.users[user_id]
        start_dt = self.parse_time(start)
        end_dt = self.parse_time(end)

        req_id = next(self._request_counter)
        key = (user.priority, start_dt, user_id, req_id)

        req = BookingRequest(
            sort_key=key,
            request_id=req_id,
            user_id=user_id,
            resource_id=resource_id,
            start=start_dt,
            end=end_dt
        )

        if self._can_allocate(req):
            self._allocate(req)
            print(f"Booking confirmed (ID {req_id})")
        else:
            self.waitlist[resource_id].append(req)
            print(f"Added to waitlist (ID {req_id})")

    def _can_allocate(self, req: BookingRequest) -> bool:
        for b in self.allocations[req.resource_id]:
            if self.overlaps(b.start, b.end, req.start, req.end):
                return False
        return True

    def _allocate(self, req: BookingRequest):
        bid = next(self._booking_counter)
        booking = Booking(
            booking_id=bid,
            user_id=req.user_id,
            resource_id=req.resource_id,
            start=req.start,
            end=req.end
        )
        self.allocations[req.resource_id].append(booking)
        self.allocations[req.resource_id].sort(key=lambda b: b.start)

    

    def cancel_booking(self, booking_id: int):
        for rid, bookings in self.allocations.items():
            for b in bookings:
                if b.booking_id == booking_id:
                    bookings.remove(b)
                    print(f"Cancelled booking {booking_id}")
                    self._promote_waitlist(rid)
                    return
        print("Booking not found")

    def _promote_waitlist(self, resource_id: int):
        if not self.waitlist[resource_id]:
            return

        heap = []
        while self.waitlist[resource_id]:
            heapq.heappush(heap, self.waitlist[resource_id].popleft())

        while heap:
            req = heapq.heappop(heap)
            if self._can_allocate(req):
                self._allocate(req)
                print(f"Waitlist promoted: Request {req.request_id}")
            else:
                self.waitlist[resource_id].append(req)

    

    def report(self):
        print("\n=== Allocations ===")
        for rid, bookings in self.allocations.items():
            print(f"\nResource {rid} ({self.resources[rid].name})")
            for b in bookings:
                user = self.users[b.user_id]
                print(f"  Booking {b.booking_id} | {user.name} "
                      f"| {b.start} -> {b.end}")

        print("\n=== Waitlists ===")
        for rid, q in self.waitlist.items():
            print(f"\nResource {rid} ({self.resources[rid].name})")
            for r in q:
                user = self.users[r.user_id]
                print(f"  Req {r.request_id} | {user.name} "
                      f"| {r.start} -> {r.end}")


    def save(self, filename="campus_state.json"):
        data = {
            "users": [asdict(u) for u in self.users.values()],
            "resources": [asdict(r) for r in self.resources.values()],
            "allocations": {
                rid: [
                    {
                        **asdict(b),
                        "start": b.start.isoformat(),
                        "end": b.end.isoformat()
                    }
                    for b in bookings
                ]
                for rid, bookings in self.allocations.items()
            }
        }
        with open(filename, "w") as f:
            json.dump(data, f, indent=2)
        print("State saved")

    def load(self, filename="campus_state.json"):
        with open(filename) as f:
            data = json.load(f)

        self.__init__()
        for u in data["users"]:
            self.users[u["user_id"]] = User(**u)
        for r in data["resources"]:
            self.resources[r["resource_id"]] = Resource(**r)
            self.allocations[r["resource_id"]] = []
            self.waitlist[r["resource_id"]] = deque()

        for rid, bookings in data["allocations"].items():
            for b in bookings:
                self.allocations[int(rid)].append(
                    Booking(
                        booking_id=b["booking_id"],
                        user_id=b["user_id"],
                        resource_id=b["resource_id"],
                        start=self.parse_time(b["start"]),
                        end=self.parse_time(b["end"])
                    )
                )
        print("State loaded")



def main():
    system = SmartCampusSystem()

    print("\nSmart Campus Resource System")
    print("Type 'help' for commands\n")

    while True:
        try:
            cmd = input("> ").strip().split()
        except EOFError:
            break

        if not cmd:
            continue

        match cmd[0]:

            case "help":
                print("""
Commands:
 add_user <name> <student|faculty>
 add_resource <name>
 book <user_id> <resource_id> <start> <end>
 cancel <booking_id>
 report
 save
 load
 exit
Time format: YYYY-MM-DDTHH:MM
""")

            case "add_user":
                system.add_user(cmd[1], cmd[2])

            case "add_resource":
                system.add_resource(cmd[1])

            case "book":
                system.request_booking(
                    int(cmd[1]), int(cmd[2]), cmd[3], cmd[4]
                )

            case "cancel":
                system.cancel_booking(int(cmd[1]))

            case "report":
                system.report()

            case "save":
                system.save()

            case "load":
                system.load()

            case "exit":
                sys.exit(0)

            case _:
                print("Unknown command")




def demo():
    s = SmartCampusSystem()
    s.add_user("Alice", "student")
    s.add_user("Bob", "faculty")
    s.add_resource("Lab-A")

    s.request_booking(1, 1, "2026-02-01T10:00", "2026-02-01T12:00")
    s.request_booking(2, 1, "2026-02-01T10:30", "2026-02-01T11:30")
    s.request_booking(1, 1, "2026-02-01T11:00", "2026-02-01T13:00")

    s.report()
    s.cancel_booking(1)
    s.report()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        demo()
    else:
        main()
